from dataclasses import dataclass

from rest_framework import status

from dtos import ErrorStatus


class ErrorResponseInterface:
    # 0 ~ 999 403 error
    NO_PERMISSION_NEED_LOGOUT = ErrorStatus(status.HTTP_403_FORBIDDEN, 20, '권한이 없습니다.')
    NO_PERMISSION = ErrorStatus(status.HTTP_403_FORBIDDEN, 21, '권한이 없습니다.')

    # 1000 ~ 1999 401 error
    UNAUTHORIZED_ERROR = ErrorStatus(status.HTTP_401_UNAUTHORIZED, 1000, '인증되지 않았습니다.')

    # 2000 ~ 3000 common 400 error
    INVALID_INPUT = ErrorStatus(status.HTTP_400_BAD_REQUEST, 2000, '요청이 잘못되었습니다.')
    NO_HTTP_METHOD = ErrorStatus(status.HTTP_400_BAD_REQUEST, 2001, '해당 http 요청은 지원하지 않습니다')
    DOES_NOT_EXISTS = ErrorStatus(status.HTTP_400_BAD_REQUEST, 2002, '요청한 데이터가 존재하지 않습니다')
    ALREADY_EXISTS = ErrorStatus(status.HTTP_400_BAD_REQUEST, 2003, '요청한 데이터가 이미 존재합니다.')
    EMPTY_FILE = ErrorStatus(status.HTTP_400_BAD_REQUEST, 2004, '빈 파일입니다')
    DB_INPUT_ERROR = ErrorStatus(status.HTTP_400_BAD_REQUEST, 2005, 'DB에 삽입하는 과정에서 오류가 생겼습니다')
    UNKNOWN_ERROR = ErrorStatus(status.HTTP_400_BAD_REQUEST, 2006, '알 수 없는 에러')

    # 4000 ~ 4999 accounts error
    DUPLICATED_EMAIL_ERROR = ErrorStatus(status.HTTP_400_BAD_REQUEST, 4000, '중복된 이메일입니다.')