from shipdan_application.settings.local import *

DATABASES = {
    'default': {
        'ENGINE': 'tests.database',
        'NAME': 'shipdan_application',
        'USER': 'django',
        'PASSWORD': 'django',
        'HOST': 'localhost',
        'PORT': '',
    }
}
