import pandas as pd
from sklearn.feature_extraction.text import CountVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import requests

API_KEY = "8aa35f77697c6b38a8a1302fd656362a"


def get_movie_data(movie_name):
    url = f"https://api.themoviedb.org/3/search/movie?api_key={API_KEY}&query={movie_name}"
    data = requests.get(url).json()

    if data['results']:
        movie = data['results'][0]

        poster = f"https://image.tmdb.org/t/p/w500{movie['poster_path']}" if movie['poster_path'] else ""
        rating = movie['vote_average']
        year = movie['release_date'][:4] if movie['release_date'] else "N/A"

        return poster, rating, year

    return "", "N/A", "N/A"

data = pd.read_csv("recommender/movies.csv", encoding='latin-1')

# Combine features
data['combined'] = data['genre'] + " " + data['overview']

# Convert text → numbers
cv = CountVectorizer(stop_words='english')
matrix = cv.fit_transform(data['combined'])

# Similarity
similarity = cosine_similarity(matrix)

def recommend(movie_name):
    movie_name = movie_name.lower()
    data['title_lower'] = data['title'].str.lower()

    if movie_name not in data['title_lower'].values:
        return ["Movie not found"]

    idx = data[data['title_lower'] == movie_name].index[0]

    scores = list(enumerate(similarity[idx]))
    scores = sorted(scores, key=lambda x: x[1], reverse=True)

    results = []
    for i in scores[1:5]:
            title = data.iloc[i[0]].title
            poster, rating, year = get_movie_data(title)
            results.append((title, poster, rating, year))

    return results