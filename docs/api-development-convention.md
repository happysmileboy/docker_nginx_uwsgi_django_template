# Django + Pydantic API 개발 컨벤션

## 개요
본 프로젝트는 Django REST Framework와 Pydantic을 결합한 타입 안전한 API 개발 패턴을 사용합니다.
기존의 커스텀 DTO 시스템을 Pydantic으로 완전히 대체하여 자동 타입 검증과 명확한 스키마를 제공합니다.

## 폴더 구조

```
backend/
├── dtos/                          # 전역 DTO 정의
│   ├── base.py                    # Pydantic 기반 Base DTO 클래스
│   └── {app_name}/                # 앱별 DTO
│       ├── __init__.py
│       └── {model}_dto.py
├── {app_name}/                    # Django 앱
│   ├── models.py
│   ├── serializers/               # DRF Serializer
│   │   ├── __init__.py
│   │   └── {model}_serializer.py
│   ├── services/                  # 비즈니스 로직
│   │   ├── __init__.py
│   │   └── {model}_service.py
│   ├── views/                     # ViewSet
│   │   ├── __init__.py
│   │   └── {model}_view.py
│   └── urls.py                    # Router 설정
└── tests/
    └── test_{app_name}/
        ├── test_services/
        │   └── test_{model}_service.py
        └── test_integrations/
            └── test_{model}_integration.py
```

## 1. DTO (Data Transfer Object) 작성

### 위치
`backend/dtos/{app_name}/{model}_dto.py`

### 규칙
- **Base 클래스**: `BaseInputDTO` (입력), `BaseOutputDTO` (출력) 상속
- **Field 정의**: `pydantic.Field` 사용하여 description 명시
- **타입 힌트**: 모든 필드에 명확한 타입 지정
- **Config 클래스**: 별도로 추가하지 않음 (BaseOutputDTO가 from_attributes=True 설정 포함)

### 예시
```python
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
```

## 2. Serializer 작성

### 위치
`backend/{app_name}/serializers/{model}_serializer.py`

### 규칙
- **데코레이터**: `@dto_layer(OutputDTO)` 사용 (DTO와 Serializer 연결)
- **Meta.fields**: `tuple(OutputDTO.model_fields.keys())`로 자동 매핑
- **read_only_fields**: 출력 전용 Serializer는 모든 필드를 read_only로 설정
- **__init__.py**: 별도의 import 처리 불필요 (빈 파일)

### 예시
```python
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
```

## 3. Service 레이어 작성

### 위치
`backend/{app_name}/services/{model}_service.py`

### 규칙
- **Base 클래스**: `BaseService` 상속
- **model 속성**: Django 모델 클래스 지정
- **메서드 명명**:
  - 리스트 조회: `list()`
  - 단일 조회: `retrieve(id)`
  - 생성: `create(data)`
  - 수정: `update(id, data)`
  - 삭제: `delete(id)`
- **반환값**: Serializer를 통해 DTO로 변환된 데이터 (serializer.data)
- **타입 변환**: Service에서 DTO로 직접 변환하지 않음 (Serializer 사용)

### 예시
```python
"""
User Service
"""
from accounts.models import User
from accounts.serializers.user_serializer import UserListSerializer
from core.base_service import BaseService


class UserService(BaseService):
    """User 관련 비즈니스 로직"""
    model = User

    def __init__(self, user=None):
        super(UserService, self).__init__()
        self._user = user

    def list(self):
        """
        전체 유저 리스트 조회

        Returns:
            serializer.data: 유저 리스트 데이터 (dict 형태)
        """
        users = User.objects.all()
        serializer = UserListSerializer(users, many=True)
        output_dto = serializer.data
        return output_dto
```

## 4. ViewSet 작성

### 위치
`backend/{app_name}/views/{model}_view.py`

### 규칙
- **Base 클래스**: `viewsets.GenericViewSet` 상속
- **permission_classes**: 명시적으로 설정 (예: `[AllowAny]`)
- **메서드 시그니처**: `def {action}(self, request, *args, **kwargs)`
- **응답 포맷**: `DTOResponseFormatter.run()` 사용
- **함수 기반 뷰 지양**: ViewSet 사용 권장

### 예시
```python
"""
User ViewSet
"""
from rest_framework import viewsets
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from accounts.services.user_service import UserService
from dtos.base import DTOResponseFormatter


class UserViewSet(viewsets.GenericViewSet):
    """User ViewSet"""
    permission_classes = [AllowAny]

    def list(self, request, *args, **kwargs):
        """
        유저 리스트 조회

        GET /api/accounts/users/
        """
        service = UserService()
        users = service.list()

        return Response(
            DTOResponseFormatter.run(dto_results=users),
            status=200
        )
```

## 5. URL 설정

### 위치
`backend/{app_name}/urls.py`

### 규칙
- **Router 사용**: `SimpleRouter()` 사용
- **app_name**: 네임스페이스 설정 필수
- **basename**: ViewSet 등록 시 명시적으로 지정
- **urlpatterns**: `router.urls`를 include

### 예시
```python
"""
Accounts URL Configuration
"""
from django.urls import path, include
from rest_framework.routers import SimpleRouter

from accounts.views.user_view import UserViewSet

app_name = 'accounts'

router = SimpleRouter()
router.register('users', UserViewSet, basename='users')

urlpatterns = [
    path('', include(router.urls)),
]
```

### 메인 URL 등록
`backend/config/urls.py`에 앱 URL 추가:

```python
urlpatterns = [
    # ... 기존 URL
    path('api/accounts/', include('accounts.urls')),
]
```

## 6. 테스트 작성

### 위치
- Service 테스트: `backend/tests/test_{app_name}/test_services/test_{model}_service.py`
- Integration 테스트: `backend/tests/test_{app_name}/test_integrations/test_{model}_integration.py`

### Service 테스트 규칙
- **Base 클래스**: `ServiceTestCase` 상속
- **output_dto_class**: 테스트 메서드에서 설정 (예: `List[UserOutputDTO]`)
- **검증 메서드**: `self.check_output_dto(result)` 사용
- **setUp**: 테스트 데이터 생성

### Service 테스트 예시
```python
"""
User Service 테스트
"""
from typing import List

from accounts.models import User
from accounts.services.user_service import UserService
from dtos.accounts.user_dto import UserOutputDTO
from tests.base import ServiceTestCase


class UserServiceTest(ServiceTestCase):
    """UserService 테스트"""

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

    def test_list_users(self):
        """유저 리스트 조회 테스트"""
        # Given
        self.output_dto_class = List[UserOutputDTO]
        service = UserService()

        # When
        result = service.list()

        # Then
        self.assertEqual(len(result), 2)
        self.check_output_dto(result)

        # 데이터 확인
        self.assertEqual(result[0]['email'], 'test1@example.com')
        self.assertIn('id', result[0])
        self.assertIn('date_joined', result[0])
```

### Integration 테스트 규칙
- **Base 클래스**: `IntegrationTestCase` 상속
- **URL 생성**: `reverse('{app_name}:{basename}-{action}')`
- **응답 검증**: `response.data['results']` 확인
- **DTO 검증**: `self.check_output_dto()` 사용

### Integration 테스트 예시
```python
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
```

## 7. 핵심 원칙

### 타입 안전성
- Pydantic을 활용한 자동 타입 검증
- 모든 DTO 필드에 명확한 타입 힌트
- 테스트에서 DTO 타입 검증 필수

### 레이어 분리
- **DTO**: 데이터 구조 정의 (타입 검증)
- **Serializer**: Django ORM ↔ Dict 변환 (DTO 연결)
- **Service**: 비즈니스 로직 (재사용 가능)
- **ViewSet**: HTTP 요청/응답 처리

### 데이터 흐름
```
Django Model → Serializer → Dict → DTOResponseFormatter → JSON Response
                    ↓
                DTO 타입 검증 (테스트)
```

### 중복 변환 방지
- Service에서 Serializer 사용 (DTO로 직접 변환하지 않음)
- 이유: Serializer.data가 이미 dict이므로 DTO 인스턴스로 재변환 불필요
- 테스트에서만 DTO로 타입 검증 수행

## 8. 주의사항

### ❌ 하지 말 것
- Service에서 `for` 루프로 DTO 인스턴스 생성하지 않기
- Serializer Meta.fields를 수동으로 나열하지 않기
- 함수 기반 뷰 (@api_view) 사용하지 않기
- 테스트에서 DTO 검증 생략하지 않기

### ✅ 해야 할 것
- DTO Field에 description 작성
- Serializer에 `@dto_layer` 데코레이터 적용
- Service는 serializer.data 반환
- 테스트에서 `check_output_dto()` 호출
- URL namespace 설정 (app_name)

## 9. 체크리스트

새로운 API 추가 시 확인 사항:

- [ ] DTO 작성 (dtos/{app_name}/{model}_dto.py)
  - [ ] Field에 description 추가
  - [ ] BaseOutputDTO 상속
- [ ] Serializer 작성 ({app_name}/serializers/{model}_serializer.py)
  - [ ] @dto_layer 데코레이터 적용
  - [ ] Meta.fields = tuple(DTO.model_fields.keys())
- [ ] Service 작성 ({app_name}/services/{model}_service.py)
  - [ ] BaseService 상속
  - [ ] serializer.data 반환
- [ ] ViewSet 작성 ({app_name}/views/{model}_view.py)
  - [ ] GenericViewSet 상속
  - [ ] DTOResponseFormatter.run() 사용
- [ ] URL 설정 ({app_name}/urls.py)
  - [ ] SimpleRouter 사용
  - [ ] app_name 설정
  - [ ] config/urls.py에 include
- [ ] Service 테스트 (tests/test_{app_name}/test_services/)
  - [ ] output_dto_class 설정
  - [ ] check_output_dto() 호출
- [ ] Integration 테스트 (tests/test_{app_name}/test_integrations/)
  - [ ] reverse() 사용
  - [ ] response.data['results'] 검증
  - [ ] check_output_dto() 호출
- [ ] 모든 테스트 통과 확인

## 10. 참고 예시

완전한 구현 예시는 `accounts` 앱을 참고하세요:
- DTO: `dtos/accounts/user_dto.py`
- Serializer: `accounts/serializers/user_serializer.py`
- Service: `accounts/services/user_service.py`
- ViewSet: `accounts/views/user_view.py`
- URL: `accounts/urls.py`
- Tests: `tests/test_accounts/`
