import os

import psycopg2
from django.conf import settings
from psycopg2.extensions import ISOLATION_LEVEL_AUTOCOMMIT
from django.db import connections, DEFAULT_DB_ALIAS
from django.core.management import call_command
import django


def flush_db(host, port, new_user, new_password, database_name):
    # 관리자 권한으로 PostgreSQL에 접속합니다.
    conn = psycopg2.connect(
        dbname='postgres',
        host=host,
        port=port
    )
    # 데이터베이스를 사용 중인 세션을 종료
    with conn.cursor() as cursor:
        cursor.execute(f"""
            SELECT pg_terminate_backend(pg_stat_activity.pid)
            FROM pg_stat_activity
            WHERE pg_stat_activity.datname = %s;
        """, (database_name,))

    try:
        conn.set_isolation_level(ISOLATION_LEVEL_AUTOCOMMIT)
        # 기존 유저를 삭제합니다
        try:
            create_user_query = f"DELETE USER {new_user}"
            with conn.cursor() as cur:
                cur.execute(create_user_query, (new_password,))
                conn.commit()
        except:
            pass

        # 사용자 생성 쿼리를 준비하고 실행합니다.
        try:
            create_user_query = f"CREATE USER {new_user} WITH PASSWORD %s createdb"
            with conn.cursor() as cur:
                cur.execute(create_user_query, (new_password,))
                conn.commit()
        except:
            pass

        # 데이터베이스 삭제 쿼리를 준비하고 실행합니다.
        drop_db_query = f"DROP DATABASE IF EXISTS {database_name}"
        with conn.cursor() as cur:
            cur.execute(drop_db_query)
            conn.commit()

        # 데이터베이스 생성 쿼리를 준비하고 실행합니다.
        create_db_query = f"CREATE DATABASE {database_name}"
        with conn.cursor() as cur:
            cur.execute(create_db_query)
            conn.commit()

        print("db flush successfully!")

    except psycopg2.Error as e:
        print("Error:", e)
    finally:
        conn.close()


def migrate_db():
    for conn in connections.all():
        conn.close()
    call_command('migrate')


if __name__ == "__main__":
    print('start flush db')
    host = "localhost"
    port = "5432"
    new_user = "django"  # 새로운 사용자명
    new_password = "django"  # 새로운 사용자 비밀번호
    database_name = "application"
    flush_db(host, port, new_user, new_password, database_name)
    print('end flush db')
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    settings.DATABASES['default'] = {
        'ENGINE': 'tests.database',
        'NAME': 'application',
        'USER': 'django',
        'PASSWORD': 'django',
        'HOST': 'localhost',
        'PORT': '',
    }

    django.setup()
    if settings.DATABASES['default']['HOST'] != 'localhost':
        raise Exception('env를 확인해주세요! local db를 보고 있지 않습니다')
    print('start migrate')
    migrate_db()
    print('end migrate')