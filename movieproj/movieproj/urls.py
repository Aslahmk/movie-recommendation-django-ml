from django.contrib import admin
from django.urls import path, include
from django.contrib.auth.views import LogoutView
from recommender.views import custom_login

urlpatterns = [
    path('admin/', admin.site.urls),

    path('', include('recommender.urls')),   # ✅ include here
    path('accounts/login/', custom_login, name='login'),
    path('accounts/logout/', LogoutView.as_view(), name='logout'),
]