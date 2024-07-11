import six
from django.utils.dateparse import parse_datetime, parse_date, parse_time
from rest_framework import ISO_8601
from rest_framework.fields import DateTimeField, DateField, TimeField
from rest_framework.settings import api_settings
import datetime

from rest_framework.utils import humanize_datetime

from core.utils.time import KST, TimeManager


def to_internal_value_datetimefield_ext(self, value):
    input_formats = getattr(self, 'input_formats', api_settings.DATETIME_INPUT_FORMATS)

    if isinstance(value, datetime.date) and not isinstance(value, datetime.datetime):
        self.fail('date')

    if isinstance(value, datetime.datetime):
        return self.enforce_timezone(value)

    if isinstance(value, float) or isinstance(value, int):
        datetime_from_timestamp = datetime.datetime.fromtimestamp(value)
        return self.enforce_timezone(datetime_from_timestamp)

    for input_format in input_formats:
        if input_format.lower() == ISO_8601:
            try:
                parsed = parse_datetime(value)
                if parsed is not None:
                    return self.enforce_timezone(parsed)
            except (ValueError, TypeError):
                pass
        else:
            try:
                parsed = self.datetime_parser(value, input_format)
                return self.enforce_timezone(parsed)
            except (ValueError, TypeError):
                pass

    humanized_format = humanize_datetime.datetime_formats(input_formats)
    self.fail('invalid', format=humanized_format)


def to_internal_value_datefield_ext(self, value):
    input_formats = getattr(self, 'input_formats', api_settings.DATE_INPUT_FORMATS)

    if isinstance(value, datetime.datetime):
        self.fail('datetime')

    if isinstance(value, datetime.date):
        return value

    if isinstance(value, float) or isinstance(value, int):
        datetime_from_timestamp = datetime.datetime.fromtimestamp(value)
        return self.enforce_timezone(datetime_from_timestamp).date()

    for input_format in input_formats:
        if input_format.lower() == ISO_8601:
            try:
                parsed = parse_date(value)
            except (ValueError, TypeError):
                pass
            else:
                if parsed is not None:
                    return parsed
        else:
            try:
                parsed = self.datetime_parser(value, input_format)
            except (ValueError, TypeError):
                pass
            else:
                return parsed.date()

    humanized_format = humanize_datetime.date_formats(input_formats)
    self.fail('invalid', format=humanized_format)


def to_internal_value_timefield_ext(self, value):
    input_formats = getattr(self, 'input_formats', api_settings.TIME_INPUT_FORMATS)

    if isinstance(value, datetime.time):
        return value

    if isinstance(value, float) or isinstance(value, int):
        datetime_from_timestamp = datetime.datetime.fromtimestamp(value, tz=KST)
        return datetime_from_timestamp.time()

    for input_format in input_formats:
        if input_format.lower() == ISO_8601:
            try:
                parsed = parse_time(value)
            except (ValueError, TypeError):
                pass
            else:
                if parsed is not None:
                    return parsed
        else:
            try:
                parsed = self.datetime_parser(value, input_format)
            except (ValueError, TypeError):
                pass
            else:
                return parsed.time()

    humanized_format = humanize_datetime.time_formats(input_formats)
    self.fail('invalid', format=humanized_format)


def to_representation_datetimefield_ext(self, value):
    if not value:
        return None

    output_format = getattr(self, 'format', api_settings.DATETIME_FORMAT)

    if output_format is None or isinstance(value, six.string_types):
        return value

    if output_format.lower() == ISO_8601:
        value = self.enforce_timezone(value)
        value = value.isoformat()
        if value.endswith('+00:00'):
            value = value[:-6] + 'Z'
        return value

    # FOR INTEGER RESULT 'DATETIME_FORMAT': '%s',
    # return int(value.strftime(output_format))

    # FOR FLOAT RESULT 'DATETIME_FORMAT': '%s.%f',
    return value.timestamp()


def to_representation_datefield_ext(self, value):
    if not value:
        return None

    output_format = getattr(self, 'format', api_settings.DATETIME_FORMAT)

    if output_format is None or isinstance(value, six.string_types):
        return value

    assert not isinstance(value, datetime.datetime), (
        'Expected a `date`, but got a `datetime`. Refusing to coerce, '
        'as this may mean losing timezone information. Use a custom '
        'read-only field and deal with timezone issues explicitly.'
    )

    if output_format.lower() == ISO_8601:
        return value.isoformat()

    # FOR INTEGER RESULT 'DATETIME_FORMAT': '%s',
    # return int(value.strftime(output_format))

    # FOR FLOAT RESULT 'DATETIME_FORMAT': '%s.%f',
    # 일단 한국시간으로 처리. 나중에 locale로 처리해야함
    return datetime.datetime(
        value.year, value.month, value.day,
        tzinfo=KST
    ).timestamp()


def to_representation_timefield_ext(self, value):
    """
    front-end에게 주는 타임 필드값 역시 타임스탬프입니다.
    오늘 날짜로 datetime을 만든 다음 timefield 값(시, 분, 초)만 변경한 후 .timestamp()하여 넘깁니다.
    """
    if value in (None, ''):
        return None

    output_format = getattr(self, 'format', api_settings.TIME_FORMAT)

    if output_format is None or isinstance(value, str):
        return value

    # Applying a `TimeField` to a datetime value is almost always
    # not a sensible thing to do, as it means naively dropping
    # any explicit or implicit timezone info.
    assert not isinstance(value, datetime.datetime), (
        'Expected a `time`, but got a `datetime`. Refusing to coerce, '
        'as this may mean losing timezone information. Use a custom '
        'read-only field and deal with timezone issues explicitly.'
    )

    if output_format.lower() == ISO_8601:
        return value.isoformat()
    # 오늘의 날짜로 처리
    today = TimeManager.today()
    print(value)
    return datetime.datetime(
        today.year, today.month, today.day, value.hour, value.minute, value.second,
        tzinfo=KST
    ).timestamp()


DateTimeField.to_internal_value = to_internal_value_datetimefield_ext
DateField.to_internal_value = to_internal_value_datefield_ext
TimeField.to_internal_value = to_internal_value_timefield_ext
DateTimeField.to_representation = to_representation_datetimefield_ext
DateField.to_representation = to_representation_datefield_ext
TimeField.to_representation = to_representation_timefield_ext
