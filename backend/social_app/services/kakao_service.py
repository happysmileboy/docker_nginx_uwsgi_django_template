from typing import Optional, Union

from allauth.socialaccount.providers.kakao.provider import KakaoProvider
from allauth.socialaccount.providers.kakao.views import KakaoOAuth2Adapter

from dtos.social import OauthStateInputDTO
from social_app.services.base_service import BaseSocialLoginService


class KakaoLoginService(BaseSocialLoginService):
    """카카오 로그인 서비스"""

    adapter_class = KakaoOAuth2Adapter
    provider_class = KakaoProvider

    def __init__(self, state: Optional[Union[OauthStateInputDTO]] = None, **kwargs):
        super().__init__(**kwargs)
        self.state: OauthStateInputDTO = state

    def handle_callback(self):
        """카카오 OAuth 콜백 처리"""
        return super().handle_callback()
