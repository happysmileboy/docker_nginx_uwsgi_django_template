"""
User 관련 DTO
Pydantic 기반으로 타입 검증 자동화
"""
from datetime import datetime
from typing import Optional
from pydantic import Field

from dtos.base import BaseOutputDTO


class UserOutputDTO(BaseOutputDTO):
    """
    User 출력 DTO

    User 모델의 데이터를 API 응답으로 변환
    """
    id: int = Field(..., description="유저 ID")
    email: Optional[str] = Field(None, description="이메일")
    is_staff: bool = Field(..., description="스태프 여부")
    is_superuser: bool = Field(..., description="슈퍼유저 여부")
    is_active: bool = Field(..., description="활성화 여부")
    is_ghost: bool = Field(..., description="탈퇴 여부")
    last_login: Optional[datetime] = Field(None, description="마지막 로그인")
    date_joined: datetime = Field(..., description="가입일")
