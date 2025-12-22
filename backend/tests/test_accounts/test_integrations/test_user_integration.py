"""
User Integration 테스트
"""
from typing import List

from django.urls import reverse

from accounts.models import User
from dtos.accounts.user_dto import UserOutputDTO
from tests.base import IntegrationTestCase


class UserIntegrationTest(IntegrationTestCase):
    """User API Integration 테스트"""

    def setUp(self):
        """테스트 데이터 생성"""
        User.objects.create_user(
            email='test1@example.com',
            password='password123'
        )
        User.objects.create_user(
            email='test2@example.com',
            password='password123'
        )

    def test_get_user_list(self):
        """GET /api/accounts/users/ - 유저 리스트 조회"""
        # Given
        self.output_dto_class = List[UserOutputDTO]
        url = reverse('accounts:users-list')

        # When
        response = self.client.get(url)

        # Then
        self.assertEqual(response.status_code, 200)
        self.assertIn('results', response.data)

        results = response.data['results']
        self.assertEqual(len(results), 2)

        # DTO 검증
        self.check_output_dto(results)

        # 데이터 확인
        emails = [user['email'] for user in results]
        self.assertIn('test1@example.com', emails)
        self.assertIn('test2@example.com', emails)
