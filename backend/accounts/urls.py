"""
Accounts URL Configuration
"""
from django.urls import path, include
from rest_framework.routers import SimpleRouter

from accounts.views.user_view import UserViewSet

app_name = 'accounts'

router = SimpleRouter()
router.register('users', UserViewSet, basename='users')

urlpatterns = [
    path('', include(router.urls)),
]
