from config.settings.base import *
from config.settings.secrets import get_secrets

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = get_secrets('SECRET_KEY')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

# Database
# https://docs.djangoproject.com/en/4.0/ref/settings/#databases
DB_MODE = get_secrets('DB_MODE')

if DB_MODE == 'REMOTE':
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': get_secrets('DATABASE_NAME'),
            'USER': get_secrets('DATABASE_USER'),
            'PASSWORD': get_secrets('DATABASE_PASSWORD'),
            'HOST': get_secrets('DATABASE_HOST'),
            'PORT': get_secrets('DATABASE_PORT'),
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'tests.database',
            'NAME': 'application',
            'USER': 'django',
            'PASSWORD': 'django',
            'HOST': 'localhost',
            'PORT': '',
        }
    }

# AWS MEDIA
AWS_REGION = get_secrets('AWS_REGION')
AWS_STORAGE_BUCKET_NAME = get_secrets('AWS_STORAGE_BUCKET_NAME')
AWS_ACCESS_KEY_ID = get_secrets('AWS_ACCESS_KEY_ID')
AWS_SECRET_ACCESS_KEY = get_secrets('AWS_SECRET_ACCESS_KEY')

AWS_QUERYSTRING_AUTH = False
AWS_S3_HOST = 's3.%s.amazonaws.com' % AWS_REGION
AWS_S3_CUSTOM_DOMAIN = get_secrets('AWS_CLOUDFRONT_DOMAIN')

# Static Setting
AWS_STATIC_LOCATION = 'static'
STATIC_URL = "https://%s/%s/" % (AWS_S3_CUSTOM_DOMAIN, AWS_STATIC_LOCATION)

# Media Setting
MEDIA_URL = "https://%s/" % AWS_S3_CUSTOM_DOMAIN

# Kakao OAuth
KAKAO_REST_API_KEY = get_secrets('KAKAO_REST_API_KEY')

# django-allauth Social Account Providers
SOCIALACCOUNT_PROVIDERS = {
    'kakao': {
        'APP': {
            'client_id': KAKAO_REST_API_KEY,
            'secret': KAKAO_REST_API_KEY,
            'key': ''
        }
    }
}