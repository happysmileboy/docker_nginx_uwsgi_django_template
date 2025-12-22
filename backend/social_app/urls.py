from django.urls import path, include
from rest_framework.routers import SimpleRouter

from social_app.views import KakaoLoginViewSet

app_name = 'social'

router = SimpleRouter()
router.register('kakao', KakaoLoginViewSet, basename='kakao')

urlpatterns = [
    path('', include(router.urls)),
]
