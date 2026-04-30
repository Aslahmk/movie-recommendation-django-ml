from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('recommend/', views.get_recommendations, name='recommend'),
    path('suggest/', views.suggest, name='suggest'),
    path('signup/', views.signup, name='signup'),
    path('admin/users/', views.user_activity, name='user_activity'),
    
    # Movie Details
    path('movie/<int:movie_id>/', views.movie_details, name='movie_details'),
    
    # Watchlist
    path('watchlist/', views.watchlist, name='watchlist'),
    path('watchlist/add/<int:movie_id>/', views.add_to_watchlist, name='add_to_watchlist'),
    path('watchlist/remove/<int:movie_id>/', views.remove_from_watchlist, name='remove_from_watchlist'),
    path('watchlist/watched/<int:movie_id>/', views.mark_watched, name='mark_watched'),
    
    # Ratings
    path('movie/<int:movie_id>/rate/', views.rate_movie, name='rate_movie'),
    path('my-ratings/', views.my_ratings, name='my_ratings'),
]