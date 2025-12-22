from django.contrib.auth import get_user_model
from rest_framework import permissions

from core.base_service import BaseService
from core.error_interface import ErrorResponseInterface


User = get_user_model()

class IsAuthenticated(permissions.BasePermission):
    def has_permission(self, request, view):
        if not bool(request.user and request.user.is_authenticated):
            raise BaseService.ServiceException(ErrorResponseInterface.UNAUTHORIZED_ERROR)
        return True


class IsOnboardingFinished(permissions.BasePermission):
    def has_permission(self, request, view):
        if not bool(request.user and request.user.is_authenticated):
            raise BaseService.ServiceException(ErrorResponseInterface.UNAUTHORIZED_ERROR)
        return True
