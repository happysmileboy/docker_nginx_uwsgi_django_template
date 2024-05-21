import contextlib
import inspect
import warnings
from collections import defaultdict
import functools
from typing import List, get_origin, get_args

from rest_framework.response import Response
from rest_framework.utils.serializer_helpers import ReturnList

from core.base_service import ServiceException
from dtos import BaseInputDTO, BaseOutputDTO, DTOChecker, DTOFormatter, ErrorStatus
from django.db import connection
from rest_framework.test import APITestCase

from tests.utils.warning import SqlDuplicateWarning, SqlSimilarWarning

all_cases = {}


class DefaultTestCase(APITestCase):
    input_dto_class = None
    output_dto_class = None

    def check_output_dto(self, dto):
        if self.output_dto_class is None:
            self.fail('you have to set output_dto_class or use @dto_wrapper')
        if getattr(dto, 'serializer', None) is not None:
            if not hasattr(dto.serializer, 'dto_class'):
                self.fail(f'{dto.serializer} does not have "dto_class"')
            if type(dto) is ReturnList:
                self.assertTrue(
                    List[dto.serializer.dto_class] is self.output_dto_class,
                    f'해당 dto: {dto.serializer.dto_class}\n'
                    f'가져야 할 dto: {self.output_dto_class}'
                )
            else:
                self.assertTrue(
                    dto.serializer.dto_class is self.output_dto_class,
                    f'해당 dto: {dto.serializer.dto_class}\n'
                    f'가져야 할 dto: {self.output_dto_class}'
                )
        if get_origin(self.output_dto_class) == list:
            DTOChecker.run(dto, get_args(self.output_dto_class)[0])
        else:
            DTOChecker.run(dto, self.output_dto_class)

    def change_to_output_dto(self, dto) -> output_dto_class:
        output_dto = DTOFormatter.run(dto, self.output_dto_class)
        return output_dto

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
