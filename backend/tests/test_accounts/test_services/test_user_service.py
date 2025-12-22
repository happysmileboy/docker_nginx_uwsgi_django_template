"""
User Service 테스트
"""
from typing import List

from accounts.models import User
from accounts.services.user_service import UserService
from dtos.accounts.user_dto import UserOutputDTO
from tests.base import ServiceTestCase


class UserServiceTest(ServiceTestCase):
    """UserService 테스트"""

    def setUp(self):
        """테스트 데이터 생성"""
        # 테스트 유저 생성
        User.objects.create_user(
            email='test1@example.com',
            password='password123'
        )
        User.objects.create_user(
            email='test2@example.com',
            password='password123'
        )

    def test_list_users(self):
        """유저 리스트 조회 테스트"""
        # Given
        self.output_dto_class = List[UserOutputDTO]
        service = UserService()

        # When
        result = service.list()

        # Then
        self.assertEqual(len(result), 2)
        self.check_output_dto(result)

        # 첫 번째 유저 확인
        self.assertEqual(result[0]['email'], 'test1@example.com')
        self.assertIn('id', result[0])
        self.assertIn('date_joined', result[0])
