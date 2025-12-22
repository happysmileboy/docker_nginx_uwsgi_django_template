from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from allauth.socialaccount.models import SocialAccount


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    """커스텀 소셜 계정 어댑터"""

    def pre_social_login(self, request, sociallogin):
        """
        소셜 로그인 전에 호출되는 메서드
        기존에 같은 이메일로 가입된 유저가 있으면 연결
        """
        # 이미 연결된 경우 스킵
        if sociallogin.is_existing:
            return

        # 이메일이 없으면 스킵
        if not sociallogin.email_addresses:
            return

        email = sociallogin.email_addresses[0].email

        # 같은 이메일을 가진 기존 유저 찾기
        from accounts.models import User
        try:
            user = User.objects.get(email=email)

            # 기존 유저와 소셜 계정 연결
            sociallogin.connect(request, user)

        except User.DoesNotExist:
            # 새로운 유저
            pass
