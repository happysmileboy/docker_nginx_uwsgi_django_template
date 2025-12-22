from rest_framework_simplejwt.authentication import JWTAuthentication


class JWTCookieAuthentication(JWTAuthentication):
    """
    JWT 쿠키 인증
    - 쿠키에서 JWT를 읽어서 인증 처리
    """

    def authenticate(self, request):
        # 쿠키에서 JWT 읽기
        jwt_token = request.COOKIES.get('jwt')
        if jwt_token:
            # Authorization 헤더 형식으로 설정
            request.META['HTTP_AUTHORIZATION'] = f'Bearer {jwt_token}'

        return super().authenticate(request)
