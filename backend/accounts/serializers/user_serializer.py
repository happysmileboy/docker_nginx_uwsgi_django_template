"""
User Serializer
"""
from rest_framework import serializers

from accounts.models import User
from dtos.base import dto_layer
from dtos.accounts.user_dto import UserOutputDTO


@dto_layer(UserOutputDTO)
class UserListSerializer(serializers.ModelSerializer):
    """
    User 리스트 출력 Serializer
    """

    class Meta:
        model = User
        # Pydantic 모델의 필드를 자동으로 가져옴
        fields = tuple(UserOutputDTO.model_fields.keys())
        read_only_fields = fields
