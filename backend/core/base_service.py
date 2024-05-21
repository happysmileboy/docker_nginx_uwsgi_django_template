from django.db.models import QuerySet, Model
from rest_framework.exceptions import APIException

from dtos import ErrorStatus


class ServiceException(APIException):
    def __init__(self, error_status: ErrorStatus, message=None):
        self.detail = dict(
            errors=error_status.error_msg if message is None else message,
            code=error_status.error_code
        )
        self.status_code = error_status.http_status


class BaseService:
    model: Model = None

    ServiceException = ServiceException

    def __init__(self, queryset: QuerySet = None):
        if queryset is None:
            queryset = self.get_queryset()
        self.queryset: QuerySet = queryset

    def get_queryset(self) -> QuerySet:
        if self.model is None:
            raise Exception('you have to set default model.')
        return self.model.objects.all()
