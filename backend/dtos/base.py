"""
Pydantic 기반 DTO 시스템

기존 커스텀 DTO 시스템을 Pydantic으로 대체
"""
from typing import Optional, Union, Any, TypeVar, Generic
from pydantic import BaseModel, ConfigDict, Field
from rest_framework.response import Response


# Pydantic 설정
class BaseDTOConfig:
    """기본 DTO 설정"""
    # camelCase 자동 변환 비활성화 (snake_case 유지)
    populate_by_name = True
    # 추가 필드 허용 안함
    extra = 'forbid'
    # validation 에러 시 자세한 정보 제공
    validate_assignment = True
    # JSON 스키마 생성 시 사용
    json_schema_extra = {}


class BaseDTO(BaseModel):
    """
    기본 DTO 클래스

    기존 BaseDTO의 기능을 Pydantic BaseModel로 대체:
    - 타입 체크: Pydantic의 자동 validation
    - JSON 변환: model_dump(), model_validate()
    - 스키마 생성: model_json_schema()
    """
    model_config = ConfigDict(
        populate_by_name=True,
        extra='forbid',
        validate_assignment=True,
    )

    def to_dict(self) -> dict:
        """DTO를 dict로 변환 (None 값 제외)"""
        return self.model_dump(exclude_none=True)

    def to_json(self) -> str:
        """DTO를 JSON 문자열로 변환"""
        return self.model_dump_json(exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict):
        """dict에서 DTO 생성"""
        return cls.model_validate(data)

    @classmethod
    def from_orm(cls, obj):
        """Django 모델에서 DTO 생성"""
        return cls.model_validate(obj, from_attributes=True)


class BaseInputDTO(BaseDTO):
    """
    입력 DTO 베이스 클래스
    API 요청 데이터 검증에 사용
    """
    pass


class BaseOutputDTO(BaseDTO):
    """
    출력 DTO 베이스 클래스
    API 응답 데이터에 사용
    """
    model_config = ConfigDict(
        from_attributes=True,  # ORM 모델에서 변환 가능
        populate_by_name=True,
        extra='forbid',
    )


class ErrorStatus:
    """
    에러 상태 정의 클래스
    기존 ErrorStatus와 동일한 인터페이스 유지
    """
    http_status: int
    error_code: int
    error_msg: str

    def __init__(self, http_status: int, error_code: int, error_msg: str = ''):
        self.http_status = http_status
        self.error_code = min(error_code, abs(error_code))
        self.error_msg = error_msg

    def as_md(self, error_msg: Optional[str] = None, description: Optional[str] = None) -> str:
        """Markdown 형식으로 에러 표시"""
        md = f'> **{description}**\n\n' if description else ''
        md += '```\n{\n'
        md += f'\t"status_code": {self.http_status},\n'
        md += f'\t"code": {self.error_code},\n'
        md += f'\t"errors": "{error_msg or self.error_msg}"\n'
        md += '}\n'
        md += '```\n'
        return md


class ResponseDTO(BaseModel):
    """
    API 응답 포맷 DTO
    기존 BaseResponseDTO 대체
    """
    model_config = ConfigDict(extra='forbid')

    results: Optional[Any] = None
    errors: Optional[Union[list, dict, str]] = None
    code: Optional[int] = None
    amplitude: Optional[Union[list, dict, str]] = None
    count: Optional[int] = None
    next: Optional[str] = None
    prev: Optional[str] = None


T = TypeVar('T', bound=BaseOutputDTO)


class PaginationResponseDTO(BaseModel, Generic[T]):
    """
    페이지네이션 응답 DTO
    """
    model_config = ConfigDict(extra='forbid')

    results: list[T]
    count: int
    next: Optional[str] = None
    prev: Optional[str] = None


class DTOResponseFormatter:
    """
    DTO 응답 포맷터
    기존 DTOResponseFormatter와 동일한 인터페이스 유지
    """

    @staticmethod
    def run(
        dto_results: Optional[Union[BaseDTO, dict, list]] = None,
        errors: Optional[Union[list, dict, str]] = None,
        code: Optional[Union[int, str]] = None,
        amplitude: Optional[Union[BaseDTO, dict]] = None,
        count: Optional[int] = None,
        next: Optional[str] = None,
        prev: Optional[str] = None
    ) -> dict:
        """기본 응답 포맷"""
        rtn = {}

        # Pydantic 모델인 경우 dict로 변환
        if isinstance(dto_results, BaseDTO):
            dto_results = dto_results.to_dict()
        elif isinstance(dto_results, list) and len(dto_results) > 0 and isinstance(dto_results[0], BaseDTO):
            dto_results = [item.to_dict() for item in dto_results]

        if dto_results is not None:
            rtn['results'] = dto_results
        if errors is not None:
            rtn['errors'] = errors
        if code is not None:
            rtn['code'] = code
        if amplitude is not None:
            if isinstance(amplitude, BaseDTO):
                amplitude = amplitude.to_dict()
            rtn['amplitude'] = amplitude
        if count is not None:
            rtn['count'] = count
        if next is not None:
            rtn['next'] = next
        if prev is not None:
            rtn['prev'] = prev

        return rtn

    @staticmethod
    def error_run(
        error_interface: ErrorStatus,
        error_msg: Optional[str] = None,
        error_code: Optional[int] = None,
        http_code: Optional[int] = None,
    ) -> Response:
        """에러 응답 생성"""
        return Response(
            DTOResponseFormatter.run(
                errors=error_interface.error_msg if error_msg is None else error_msg,
                code=error_interface.error_code if error_code is None else error_code
            ),
            status=error_interface.http_status if http_code is None else http_code
        )

    @staticmethod
    def pagination_run(
        dto_results: Optional[Union[list, dict]] = None,
        errors: Optional[Union[list, dict, str]] = None,
        code: Optional[Union[int, str]] = None,
        amplitude: Optional[Union[BaseDTO, dict]] = None,
        count: Optional[int] = None,
        next: Optional[str] = None,
        prev: Optional[str] = None
    ) -> dict:
        """페이지네이션 응답 포맷"""
        rtn = {}
        rtn['count'] = count
        rtn['prev'] = prev
        rtn['next'] = next

        # Pydantic 모델 리스트 처리
        if isinstance(dto_results, list) and len(dto_results) > 0 and isinstance(dto_results[0], BaseDTO):
            dto_results = [item.to_dict() for item in dto_results]

        if dto_results is not None:
            rtn['results'] = dto_results
        if errors is not None:
            rtn['errors'] = errors
        if code is not None:
            rtn['code'] = code
        if amplitude is not None:
            if isinstance(amplitude, BaseDTO):
                amplitude = amplitude.to_dict()
            rtn['amplitude'] = amplitude

        return rtn


def create_response_schema(output_dto_class: type[BaseOutputDTO], many: bool = False):
    """
    응답 스키마 생성 헬퍼

    기존 DTOResponse, PaginationDTOResponse 대체

    Usage:
        # Single object response
        CounselingSessionResponse = create_response_schema(CounselingSessionOutputDTO)

        # List response
        CounselingSessionListResponse = create_response_schema(CounselingSessionOutputDTO, many=True)
    """
    if many:
        class ListResponseDTO(BaseModel):
            results: list[output_dto_class]

            model_config = ConfigDict(extra='allow')

        return ListResponseDTO
    else:
        class SingleResponseDTO(BaseModel):
            results: output_dto_class

            model_config = ConfigDict(extra='allow')

        return SingleResponseDTO


def create_pagination_schema(output_dto_class: type[BaseOutputDTO]):
    """
    페이지네이션 스키마 생성 헬퍼

    Usage:
        CounselingSessionPaginationResponse = create_pagination_schema(CounselingSessionOutputDTO)
    """
    class PaginationResponse(BaseModel):
        results: list[output_dto_class]
        count: int
        next: Optional[str] = None
        prev: Optional[str] = None

        model_config = ConfigDict(extra='allow')

    return PaginationResponse


def dto_layer(dto_class):
    """
    DRF Serializer와 Pydantic DTO를 연결하는 데코레이터

    Usage:
        @dto_layer(UserOutputDTO)
        class UserListSerializer(serializers.ModelSerializer):
            ...

    Serializer의 data를 자동으로 Pydantic DTO로 변환 가능하도록 연결
    """
    def decorator(serializer_class):
        # 원본 __init__ 저장
        original_init = serializer_class.__init__

        def __init__(self, *args, **kwargs):
            # 원본 init 호출
            original_init(self, *args, **kwargs)
            # dto_class 속성 추가
            self.dto_class = dto_class

        # __init__ 교체
        serializer_class.__init__ = __init__

        # 클래스 속성으로도 저장 (테스트에서 접근 가능하도록)
        serializer_class.dto_class = dto_class

        return serializer_class

    return decorator
