"""
DRF Spectacular와 Pydantic 연동

Pydantic 모델을 OpenAPI 스키마로 자동 변환
"""
from typing import Any
from drf_spectacular.extensions import OpenApiSerializerExtension
from drf_spectacular.openapi import AutoSchema
from drf_spectacular.plumbing import build_basic_type, build_array_type, build_object_type
from pydantic import BaseModel


class PydanticSchemaExtension(OpenApiSerializerExtension):
    """
    Pydantic 모델을 DRF Spectacular 스키마로 변환
    """
    target_class = 'dtos.pydantic_base.BaseDTO'

    def map_serializer(self, auto_schema: AutoSchema, direction: str):
        """Pydantic 모델을 OpenAPI 스키마로 변환"""
        pydantic_model = self.target

        if isinstance(pydantic_model, type) and issubclass(pydantic_model, BaseModel):
            # Pydantic의 JSON 스키마를 OpenAPI 스키마로 변환
            json_schema = pydantic_model.model_json_schema()
            return self._convert_json_schema_to_openapi(json_schema, auto_schema)

        return auto_schema._map_serializer_field(self.target, direction)

    def _convert_json_schema_to_openapi(self, json_schema: dict, auto_schema: AutoSchema) -> dict:
        """
        Pydantic JSON Schema를 OpenAPI Schema로 변환

        Pydantic v2는 JSON Schema를 생성하므로 이를 OpenAPI 3.0 스키마로 변환
        """
        openapi_schema = {}

        # 타입 변환
        if 'type' in json_schema:
            openapi_schema['type'] = json_schema['type']

        # 프로퍼티 변환
        if 'properties' in json_schema:
            openapi_schema['properties'] = {}
            for prop_name, prop_schema in json_schema['properties'].items():
                openapi_schema['properties'][prop_name] = self._convert_property(prop_schema, auto_schema)

        # Required 필드
        if 'required' in json_schema:
            openapi_schema['required'] = json_schema['required']

        # 설명
        if 'description' in json_schema:
            openapi_schema['description'] = json_schema['description']

        # 타이틀
        if 'title' in json_schema:
            openapi_schema['title'] = json_schema['title']

        return openapi_schema

    def _convert_property(self, prop_schema: dict, auto_schema: AutoSchema) -> dict:
        """개별 프로퍼티 변환"""
        result = {}

        # anyOf (Union 타입)
        if 'anyOf' in prop_schema:
            # 첫 번째 타입 사용 (간단하게)
            first_type = prop_schema['anyOf'][0]
            result = self._convert_property(first_type, auto_schema)
            # nullable 처리
            if {'type': 'null'} in prop_schema['anyOf']:
                result['nullable'] = True
            return result

        # 배열 타입
        if prop_schema.get('type') == 'array':
            result['type'] = 'array'
            if 'items' in prop_schema:
                result['items'] = self._convert_property(prop_schema['items'], auto_schema)
            return result

        # 객체 타입
        if prop_schema.get('type') == 'object':
            result['type'] = 'object'
            if 'properties' in prop_schema:
                result['properties'] = {}
                for name, schema in prop_schema['properties'].items():
                    result['properties'][name] = self._convert_property(schema, auto_schema)
            return result

        # 기본 타입
        if 'type' in prop_schema:
            result['type'] = prop_schema['type']

        # 포맷
        if 'format' in prop_schema:
            result['format'] = prop_schema['format']

        # 설명
        if 'description' in prop_schema:
            result['description'] = prop_schema['description']

        # enum
        if 'enum' in prop_schema:
            result['enum'] = prop_schema['enum']

        # default
        if 'default' in prop_schema:
            result['default'] = prop_schema['default']

        return result


def pydantic_to_openapi_schema(pydantic_model: type[BaseModel]) -> dict:
    """
    Pydantic 모델을 OpenAPI 스키마로 직접 변환하는 헬퍼 함수

    Usage:
        from drf_spectacular.utils import extend_schema

        @extend_schema(
            request=pydantic_to_openapi_schema(MyInputDTO),
            responses=pydantic_to_openapi_schema(MyOutputDTO)
        )
        def my_view(request):
            ...
    """
    json_schema = pydantic_model.model_json_schema()

    # $defs 참조 해결
    if '$defs' in json_schema:
        defs = json_schema.pop('$defs')
        # TODO: 필요시 참조 해결 로직 추가

    return json_schema
