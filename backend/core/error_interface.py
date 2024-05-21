from dataclasses import dataclass

from rest_framework import status

from dtos import ErrorStatus


class ErrorResponseInterface:
    # 0 ~ 999 403 error

    NO_PERMISSION_NEED_LOGOUT = ErrorStatus(status.HTTP_403_FORBIDDEN, 20, '권한이 없습니다.')
    NO_PERMISSION = ErrorStatus(status.HTTP_403_FORBIDDEN, 21, '권한이 없습니다.')