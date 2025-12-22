"""
User ViewSet
"""
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.services.user_service import UserService
from dtos.base import DTOResponseFormatter


class UserViewSet(viewsets.GenericViewSet):
    """User ViewSet"""
    permission_classes = [AllowAny]

    def list(self, request, *args, **kwargs):
        """
        유저 리스트 조회

        GET /api/accounts/users/
        """
        service = UserService()
        users = service.list()

        return Response(
            DTOResponseFormatter.run(dto_results=users),
            status=200
        )
