import contextlib
import inspect
import warnings
from collections import defaultdict
import functools
from typing import List, get_origin, get_args

from pydantic import BaseModel, ValidationError
from rest_framework.response import Response
from rest_framework.utils.serializer_helpers import ReturnList

from core.base_service import ServiceException
from dtos.base import BaseInputDTO, BaseOutputDTO, ErrorStatus
from django.db import connection
from rest_framework.test import APITestCase

from tests.utils.warning import SqlDuplicateWarning, SqlSimilarWarning

all_cases = {}


class DefaultTestCase(APITestCase):
    input_dto_class = None
    output_dto_class = None

    def check_output_dto(self, dto):
        """
        Pydantic 기반 DTO 검증

        Args:
            dto: 검증할 DTO (Pydantic BaseModel 인스턴스, dict, list 등)
        """
        if self.output_dto_class is None:
            self.fail('you have to set output_dto_class or use @dto_wrapper')

        # List 타입 처리 (List[SomeDTO])
        if get_origin(self.output_dto_class) == list:
            expected_dto_class = get_args(self.output_dto_class)[0]

            # dto가 리스트인지 확인
            if not isinstance(dto, list):
                self.fail(f'Expected list but got {type(dto)}')

            # 빈 리스트는 통과
            if len(dto) == 0:
                return

            # 각 항목 검증
            for item in dto:
                self._validate_single_dto(item, expected_dto_class)
        else:
            # 단일 DTO 검증
            self._validate_single_dto(dto, self.output_dto_class)

    def _validate_single_dto(self, dto, dto_class):
        """단일 DTO 검증"""
        # None 체크
        if dto is None:
            self.fail(f'DTO is None, expected {dto_class}')

        # Pydantic BaseModel 체크
        if isinstance(dto, BaseModel):
            # 타입 검증
            if not isinstance(dto, dto_class):
                self.fail(
                    f'DTO type mismatch:\n'
                    f'  Expected: {dto_class}\n'
                    f'  Got: {type(dto)}'
                )

            # Pydantic validation 자동 실행됨 (인스턴스 생성 시)
            # 추가 검증 필요시 여기에 작성
            return

        # dict인 경우 Pydantic 모델로 변환 시도
        if isinstance(dto, dict):
            try:
                validated_dto = dto_class.model_validate(dto)
                return
            except ValidationError as e:
                self.fail(
                    f'DTO validation failed:\n'
                    f'  Expected: {dto_class}\n'
                    f'  Errors: {e.errors()}'
                )

        # 기타 타입은 실패
        self.fail(
            f'Unsupported DTO type:\n'
            f'  Expected: {dto_class}\n'
            f'  Got: {type(dto)}'
        )

    def change_to_output_dto(self, dto):
        """
        dict 또는 ORM 객체를 output DTO로 변환

        Args:
            dto: dict, Django 모델 인스턴스, 또는 이미 DTO인 객체

        Returns:
            output_dto_class 인스턴스
        """
        if self.output_dto_class is None:
            self.fail('you have to set output_dto_class or use @dto_wrapper')

        # 이미 DTO인 경우
        if isinstance(dto, self.output_dto_class):
            return dto

        # dict에서 변환
        if isinstance(dto, dict):
            return self.output_dto_class.model_validate(dto)

        # ORM 모델에서 변환
        try:
            return self.output_dto_class.model_validate(dto, from_attributes=True)
        except ValidationError as e:
            self.fail(f'Failed to convert to DTO: {e.errors()}')

    @contextlib.contextmanager
    def sql_validator(self):
        connection.start_queries_log()
        try:
            yield
        finally:
            queries_log = connection.end_queries_log()
            warn_ls = self.generate_stats(queries_log)
            if len(warn_ls) > 0:
                frame = inspect.currentframe()
                with_frame = frame.f_back.f_back
                filename = with_frame.f_code.co_filename
                lineno = with_frame.f_lineno
                for message, warn in warn_ls[:5]:
                    warnings.warn_explicit(message, warn, filename, lineno)

    @contextlib.contextmanager
    def check_service_exception(self, error_status: ErrorStatus, message=None):
        try:
            yield
            raise Exception(f'''
            에러가 뜨지 않았습니다.
            예상 에러 : {error_status.error_code, error_status.error_msg if message is None else message}
            ''')
        except ServiceException as e:
            self.assertEquals(error_status.error_msg if message is None else message, e.detail['errors'])
            self.assertEquals(error_status.error_code, e.detail['code'])
            self.assertEquals(error_status.http_status, e.status_code)
        finally:
            pass

    @staticmethod
    def similar_key(query):
        return query['raw_sql']

    @staticmethod
    def duplicate_key(query):
        return query['sql_with_param']

    def generate_stats(self, queries_log):
        query_similar = defaultdict(int)
        query_duplicates = defaultdict(int)
        warn_ls = []
        for query in queries_log:
            query_similar[self.similar_key(query)] += 1
            query_duplicates[self.duplicate_key(query)] += 1
        for key, value in query_duplicates.items():
            if value > 1:
                warn_ls.append((f'''sql {value} duplicated: {key}''', SqlDuplicateWarning))
        for key, value in query_similar.items():
            if value > 1:
                warn_ls.append((f'''sql {value} similar: {key}''', SqlSimilarWarning))
        return warn_ls


class IntegrationTestCase(DefaultTestCase):
    def check_response_error(self, response: Response, error_status: ErrorStatus = None, message=None, is_serializer_error=False):
        """
        check_service_exception와 달리, integration에서는 에러가 떠도 try, except로 인해
        이를 에러로 체크하기 어려움.
        그래서 response 객체의 데이터와 ErrorStatus를 비교하는 형태로 처리
        """
        if is_serializer_error:
            self.assertTrue(hasattr(response.data, 'serializer'))
            return
        self.assertEquals(response.status_code, error_status.http_status)
        self.assertEquals(response.data['errors'], error_status.error_msg if message is None else message)
        self.assertEquals(response.data['code'], error_status.error_code)


class ServiceTestCase(DefaultTestCase):
    pass


def dto_wrapper(input_dto_class, output_dto_class):
    def deco(func):
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            self = args[0]
            self.input_dto_class = input_dto_class
            self.output_dto_class = output_dto_class
            return func(*args, **kwargs)

        return wrapper

    return deco
