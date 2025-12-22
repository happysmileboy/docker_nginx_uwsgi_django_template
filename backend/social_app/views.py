from django.conf import settings
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from dtos.base import DTOResponseFormatter
from dtos.social import OauthStateInputDTO
from social_app.services.kakao_service import KakaoLoginService


class KakaoLoginViewSet(viewsets.GenericViewSet):
    """카카오 로그인 ViewSet"""
    permission_classes = [AllowAny]

    @action(detail=False, methods=['post'], url_path='callback')
    def callback(self, request):
        """
        카카오 OAuth 콜백 처리

        프론트엔드에서 인가 코드를 받아서 처리
        """
        try:
            # 입력 데이터 검증
            code = request.data.get('code')
            redirect_uri = request.data.get('redirect_uri')

            if not code:
                return Response(
                    DTOResponseFormatter.run(errors='code가 필요합니다.'),
                    status=status.HTTP_400_BAD_REQUEST
                )

            # State DTO 생성
            state = OauthStateInputDTO(
                state=request.data.get('state'),
                redirect_uri=redirect_uri
            )

            # 카카오 로그인 서비스 실행
            service = KakaoLoginService(
                request=request,
                authorization_code=code,
                state=state
            )
            result = service.handle_callback()

            # JWT를 httpOnly 쿠키로 설정
            response = Response(
                DTOResponseFormatter.run(dto_results={'success': True}),
                status=status.HTTP_200_OK
            )

            # origin을 확인해서 로컬 환경 판단
            origin = request.headers.get('origin', '')
            is_local = 'localhost' in origin or '127.0.0.1' in origin

            response.set_cookie(
                key='jwt',
                value=result.access_token,
                httponly=True,
                secure=(not is_local),
                samesite=False,
                max_age=settings.JWT_COOKIE_MAX_AGE,
            )

            return response

        except ValueError as e:
            return Response(
                DTOResponseFormatter.run(errors=str(e)),
                status=status.HTTP_400_BAD_REQUEST
            )
        except Exception as e:
            return Response(
                DTOResponseFormatter.run(errors=f'서버 오류가 발생했습니다: {str(e)}'),
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    @action(detail=False, methods=['post'], url_path='login')
    def login(self, request):
        """
        카카오 앱 로그인 (추후 구현)

        프론트엔드에서 카카오 액세스 토큰을 받아서 처리
        """
        return Response(
            DTOResponseFormatter.run(errors='앱 로그인은 추후 구현 예정입니다.'),
            status=status.HTTP_501_NOT_IMPLEMENTED
        )
