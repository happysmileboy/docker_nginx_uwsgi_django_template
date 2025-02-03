import copy
import time
from contextlib import contextmanager

from django.db import DEFAULT_DB_ALIAS
from django.db.backends.postgresql.base import (
    DatabaseWrapper as PostgreDatabaseWrapper,
    CursorDebugWrapper as PostgreCursorDebugWrapper
)


class DatabaseWrapper(PostgreDatabaseWrapper):

    def __init__(self, settings_dict, alias=DEFAULT_DB_ALIAS):
        super().__init__(settings_dict, alias)

    def clear_queries_log(self):
        self.queries_log.clear()

    def start_queries_log(self):
        self.clear_queries_log()
        self.force_debug_cursor = True

    def end_queries_log(self):
        queries_log = copy.copy(self.queries_log)
        self.clear_queries_log()
        self.force_debug_cursor = False
        return queries_log

    def make_debug_cursor(self, cursor):
        return CursorDebugWrapper(cursor, self)


class CursorDebugWrapper(PostgreCursorDebugWrapper):
    @contextmanager
    def debug_sql(self, sql=None, params=None, use_last_executed_query=False, many=False):
        start = time.monotonic()
        try:
            yield
        finally:
            stop = time.monotonic()
            duration = stop - start
            raw_sql = sql
            if use_last_executed_query:
                sql = self.db.ops.last_executed_query(self.cursor, sql, params)
            try:
                times = len(params) if many else ''
            except TypeError:
                # params could be an iterator.
                times = '?'
            self.db.queries_log.append({
                'sql': '%s times: %s' % (times, sql) if many else sql,
                'time': '%.3f' % duration,
                'raw_sql': raw_sql,
                'sql_with_param': sql,
            })