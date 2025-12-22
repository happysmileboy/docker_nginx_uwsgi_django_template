from typing import Optional

from allauth.socialaccount.helpers import complete_social_login
from allauth.socialaccount.models import SocialApp, SocialToken, SocialLogin
from allauth.socialaccount.providers.base import Provider
from allauth.socialaccount.providers.oauth2.client import OAuth2Error
from allauth.socialaccount.providers.oauth2.views import OAuth2Adapter
from allauth.utils import build_absolute_uri
from django.urls import reverse
from rest_framework_simplejwt.tokens import SlidingToken

from accounts.models import User
from dtos.social import OauthLoginOutputDTO


class BaseSocialLoginService:
    """
    django-allauth 기반 소셜 로그인 서비스

    각 소셜 로그인 제공자(카카오, 애플 등)는 이 클래스를 상속받아 구현
    """

    adapter_class = None  # OAuth2Adapter 클래스
    request = None
    login: Optional[SocialLogin] = None

    class SocialLoginError(Exception):
        """소셜 로그인 에러"""
        def __init__(self, message):
            self.message = message

    def __init__(self, request, authorization_code=None, access_token=None, refresh_token=None):
        """
        Args:
            request: Django request 객체
            authorization_code: OAuth 인가 코드
            access_token: 소셜 플랫폼 액세스 토큰 (앱 로그인용)
            refresh_token: 소셜 플랫폼 리프레시 토큰
        """
        self.request = request
        self.authorization_code = authorization_code
        self._user = None
        self._is_new = False

        # access_token이 직접 제공된 경우 (앱 로그인)
        if access_token is not None:
            token = SocialToken(token=access_token, token_secret=refresh_token)
            token.app = self.social_app
            self._token = token

    def handle_callback(self) -> OauthLoginOutputDTO:
        """
        OAuth 콜백 처리 (웹 로그인)
        인가 코드 -> 액세스 토큰 -> 사용자 정보 -> JWT 토큰

        Returns:
            OauthLoginOutputDTO
        """
        if not self.authorization_code:
            raise ValueError("authorization_code가 필요합니다.")

        # 1. 인가 코드로 액세스 토큰 획득
        self.get_access_token()

        # 2. 소셜 로그인 완료 처리
        self.complete_login()

        # 3. 신규/기존 사용자 체크
        self.check_new_user()

        # 4. Django 세션 처리 및 저장 (adapter에서 기존 유저 연결 처리)
        complete_social_login(self.request, self.login)

        # 5. JWT 토큰 생성
        jwt_token = self.generate_jwt_token(self.login.user)

        return OauthLoginOutputDTO(access_token=jwt_token)

    def handle_login(self) -> OauthLoginOutputDTO:
        """
        액세스 토큰으로 직접 로그인 (앱 로그인)

        Returns:
            OauthLoginOutputDTO
        """
        # 소셜 로그인 완료 처리
        self.complete_login()

        # 신규/기존 사용자 체크
        self.check_new_user()

        # Django 세션 처리 및 저장 (adapter에서 기존 유저 연결 처리)
        complete_social_login(self.request, self.login)

        # JWT 토큰 생성
        jwt_token = self.generate_jwt_token(self.login.user)

        return OauthLoginOutputDTO(access_token=jwt_token)

    def get_access_token(self) -> SocialToken:
        """
        인가 코드로 액세스 토큰 받기

        Returns:
            SocialToken
        """
        app = self.social_app
        client = self.get_client(app)

        try:
            access_token_data = client.get_access_token(self.authorization_code)
            token = self.adapter.parse_token(access_token_data)
            token.app = app
            self._token = token
        except OAuth2Error as e:
            raise self.SocialLoginError(f"액세스 토큰 획득 실패: {str(e)}")

        return token

    def complete_login(self) -> SocialLogin:
        """
        소셜 로그인 완료 처리
        allauth의 adapter를 사용해 SocialLogin 객체 생성

        Returns:
            SocialLogin
        """
        social_login: SocialLogin = self.adapter.complete_login(
            self.request,
            self.social_app,
            self.token
        )
        social_login.token = self.token
        self.login = social_login
        self._user = social_login.user

        return social_login

    def check_new_user(self) -> bool:
        """
        신규 사용자인지 확인

        Returns:
            신규 사용자 여부
        """
        try:
            User.objects.get(email=self.login.user.email)
            self._is_new = False
        except User.DoesNotExist:
            self._is_new = True

        return self._is_new

    def get_client(self, app: SocialApp):
        """
        OAuth2 클라이언트 생성

        Args:
            app: SocialApp 인스턴스

        Returns:
            OAuth2 클라이언트
        """
        # state에 redirect_uri가 있으면 사용, 없으면 기본 callback URL 사용
        if hasattr(self, 'state') and self.state and self.state.redirect_uri:
            callback_url = self.state.redirect_uri
        else:
            callback_url = self.get_callback_url()

        provider = self.adapter.get_provider()
        scope = provider.get_scope()

        client = self.adapter.client_class(
            self.request,
            app.client_id,
            app.secret,
            self.adapter.access_token_method,
            self.adapter.access_token_url,
            callback_url,
            scope_delimiter=self.adapter.scope_delimiter,
            headers=self.adapter.headers,
            basic_auth=self.adapter.basic_auth,
        )
        return client

    def get_callback_url(self) -> str:
        """
        OAuth 콜백 URL 생성 (기본값)

        Returns:
            콜백 URL
        """
        callback_url = reverse(f'social:kakao-callback')
        return build_absolute_uri(self.request, callback_url)

    def generate_jwt_token(self, user: User) -> str:
        """
        JWT 토큰 생성

        Args:
            user: User 인스턴스

        Returns:
            JWT 토큰 문자열
        """
        token = SlidingToken.for_user(user)
        return str(token)

    @property
    def adapter(self) -> OAuth2Adapter:
        """OAuth2Adapter 인스턴스"""
        if self.adapter_class is None:
            raise Exception('adapter_class를 설정해야 합니다.')
        if self.request is None:
            raise Exception('request 파라미터가 필요합니다.')
        return self.adapter_class(self.request)

    @property
    def social_app(self) -> SocialApp:
        """SocialApp 인스턴스"""
        return self.provider.app

    @property
    def provider(self) -> Provider:
        """Provider 인스턴스"""
        return self.adapter.get_provider()

    @property
    def token(self) -> SocialToken:
        """SocialToken 인스턴스"""
        token = getattr(self, '_token', None)
        if token is not None:
            return token
        raise self.SocialLoginError('token이 설정되지 않았습니다.')

    @property
    def user(self) -> User:
        """User 인스턴스"""
        if not hasattr(self, '_user') or self._user is None:
            raise self.SocialLoginError('user가 설정되지 않았습니다.')
        return self._user

    @property
    def is_new(self) -> bool:
        """신규 사용자 여부"""
        return self._is_new
