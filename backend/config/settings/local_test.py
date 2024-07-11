from config.settings.local import *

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
