from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib.auth import login, authenticate
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Avg
from .models import UserActivity, Movie, Watchlist, Rating

from .ml_model import recommend
import pandas as pd


def get_client_ip(request):
    """Get the client's IP address from the request."""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0]
    else:
        ip = request.META.get('REMOTE_ADDR')
    return ip


# 🔐 CUSTOM LOGIN (tracks user activity)
def custom_login(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            
            # Track login activity
            UserActivity.objects.create(
                user=user,
                activity_type='login',
                ip_address=get_client_ip(request)
            )
            
            return redirect('/recommend/')
    else:
        form = AuthenticationForm()
    
    return render(request, 'registration/login.html', {'form': form})


# Load data once
data = pd.read_csv("recommender/movies.csv")


# 🏠 HOME (landing page)
def home(request):
    return render(request, 'home.html')


# 🎬 RECOMMENDATION (protected)
@login_required
def get_recommendations(request):
    result = []
    selected_genre = request.GET.get('genre', '')
    movies_dict = {}

    if request.method == 'POST':
        movie = request.POST.get('movie')
        result = recommend(movie)

        # Get or create Movie objects and build dictionary
        for item in result:
            title = item[0]
            movie_obj, created = Movie.objects.get_or_create(
                title=title,
                defaults={
                    'year': item[3] if len(item) > 3 else None,
                    'rating': item[2] if len(item) > 2 else 0,
                }
            )
            movies_dict[title] = movie_obj

        # Get all unique genres for the filter dropdown
        genres = set()
        for item in result:
            movie_obj = movies_dict.get(item[0])
            if movie_obj and movie_obj.genre:
                genres.update(movie_obj.genre.split(', '))

        # Filter by genre if selected
        if selected_genre:
            filtered_result = []
            for item in result:
                movie_obj = movies_dict.get(item[0])
                if movie_obj and selected_genre in movie_obj.genre:
                    filtered_result.append(item)
            result = filtered_result

    return render(request, 'index.html', {
        'result': result,
        'movies_dict': movies_dict,
        'genres': sorted(genres) if result else [],
        'selected_genre': selected_genre
    })


# 🔍 AUTOSUGGEST
def suggest(request):
    query = request.GET.get('q', '').lower()

    matches = data[data['title'].str.lower().str.contains(query)]
    suggestions = matches['title'].tolist()[:5]

    return JsonResponse(suggestions, safe=False)


# 🧾 SIGNUP
def signup(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()

            # Track user registration
            UserActivity.objects.create(
                user=user,
                activity_type='register',
                ip_address=get_client_ip(request)
            )

            # Auto-login the user after registration
            login(request, user)

            # Track login activity
            UserActivity.objects.create(
                user=user,
                activity_type='login',
                ip_address=get_client_ip(request)
            )

            # Redirect to recommendations after successful signup
            return redirect('/recommend/')

    else:
        form = UserCreationForm()

    return render(request, 'signup.html', {'form': form})


# 👤 USER ACTIVITY (Superuser only)
@staff_member_required
def user_activity(request):
    activities = UserActivity.objects.select_related('user').all()[:100]
    total_users = UserActivity.objects.filter(activity_type='register').count()
    active_today = UserActivity.objects.filter(
        activity_type='login'
    ).count()

    return render(request, 'admin/user_activity.html', {
        'activities': activities,
        'total_users': total_users,
        'active_today': active_today,
    })


# 📽️ MOVIE DETAILS
@login_required
def movie_details(request, movie_id):
    movie = get_object_or_404(Movie, id=movie_id)
    
    # Check if movie is in user's watchlist
    in_watchlist = Watchlist.objects.filter(user=request.user, movie=movie).exists()
    
    # Get user's rating if exists
    user_rating = Rating.objects.filter(user=request.user, movie=movie).first()
    
    # Get average rating
    avg_rating = Rating.objects.filter(movie=movie).aggregate(Avg('rating'))['rating__avg']
    
    # Get all ratings with reviews
    all_ratings = Rating.objects.filter(movie=movie).select_related('user')[:10]
    
    return render(request, 'movie_details.html', {
        'movie': movie,
        'in_watchlist': in_watchlist,
        'user_rating': user_rating,
        'avg_rating': round(avg_rating, 1) if avg_rating else None,
        'all_ratings': all_ratings,
    })


# 📋 WATCHLIST
@login_required
def watchlist(request):
    watchlist_items = Watchlist.objects.filter(user=request.user).select_related('movie')
    return render(request, 'watchlist.html', {'watchlist_items': watchlist_items})


@login_required
def add_to_watchlist(request, movie_id):
    movie = get_object_or_404(Movie, id=movie_id)
    Watchlist.objects.get_or_create(user=request.user, movie=movie)
    return redirect('watchlist')


@login_required
def remove_from_watchlist(request, movie_id):
    movie = get_object_or_404(Movie, id=movie_id)
    Watchlist.objects.filter(user=request.user, movie=movie).delete()
    return redirect('watchlist')


@login_required
def mark_watched(request, movie_id):
    movie = get_object_or_404(Movie, id=movie_id)
    watchlist_item = Watchlist.objects.filter(user=request.user, movie=movie).first()
    if watchlist_item:
        watchlist_item.watched = True
        watchlist_item.save()
    return redirect('watchlist')


# ⭐ RATINGS
@login_required
def rate_movie(request, movie_id):
    movie = get_object_or_404(Movie, id=movie_id)
    
    if request.method == 'POST':
        rating_value = request.POST.get('rating')
        review = request.POST.get('review', '')
        
        if rating_value:
            rating_obj, created = Rating.objects.update_or_create(
                user=request.user,
                movie=movie,
                defaults={'rating': int(rating_value), 'review': review}
            )
            
            # Update movie's average rating
            avg = Rating.objects.filter(movie=movie).aggregate(Avg('rating'))['rating__avg']
            movie.rating = round(avg, 1)
            movie.save()
    
    return redirect('movie_details', movie_id=movie.id)


@login_required
def my_ratings(request):
    ratings = Rating.objects.filter(user=request.user).select_related('movie')
    return render(request, 'my_ratings.html', {'ratings': ratings})
