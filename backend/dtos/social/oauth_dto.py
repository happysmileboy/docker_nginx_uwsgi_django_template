from typing import Optional
from dtos.base import BaseInputDTO, BaseOutputDTO


class OauthStateInputDTO(BaseInputDTO):
    """OAuth State 정보"""
    state: Optional[str] = None
    redirect_uri: Optional[str] = None


class OauthCallbackInputDTO(BaseInputDTO):
    """OAuth Callback 입력 데이터"""
    code: str
    redirect_uri: str
    state: Optional[str] = None


class OauthLoginOutputDTO(BaseOutputDTO):
    """OAuth 로그인 응답 데이터"""
    access_token: str
