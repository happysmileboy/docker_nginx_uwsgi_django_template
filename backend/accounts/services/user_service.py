"""
User Service
"""
from accounts.models import User
from accounts.serializers.user_serializer import UserListSerializer
from core.base_service import BaseService


class UserService(BaseService):
    """User 관련 비즈니스 로직"""
    model = User

    def __init__(self, user=None):
        super(UserService, self).__init__()
        self._user = user

    def list(self):
        """
        전체 유저 리스트 조회

        Returns:
            serializer.data: 유저 리스트 데이터 (dict 형태)
        """
        users = User.objects.all()
        serializer = UserListSerializer(users, many=True)
        output_dto = serializer.data
        return output_dto

    @property
    def user(self):
        if self._user is None:
            raise BaseService.ServiceException(
                error_status=None,  # ErrorStatus는 필요 시 정의
                message="인증되지 않은 사용자입니다."
            )
        return self._user
