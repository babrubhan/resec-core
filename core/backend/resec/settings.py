import environ
env = environ.FileAwareEnv()

import mimetypes
import os

from resec.init import first_run
from resec.utilities import resecTaskFormatter

mimetypes.add_type("text/javascript", ".js", True)
mimetypes.add_type("text/css", ".css", True)

# ==========================================================
# BASE DIRECTORY
# ==========================================================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ==========================================================
# VERSION HANDLING (robust, multi-path)
# ==========================================================
_possible_version_paths = [
    os.path.join(BASE_DIR, '.version'),                                   # resec/.version
    os.path.join(os.path.dirname(BASE_DIR), '.version'),                  # backend/.version or core/backend/.version
    os.path.join(os.path.dirname(os.path.dirname(BASE_DIR)), '.version'), # core/.version or project/.version
]

_version = 'unknown'
for p in _possible_version_paths:
    if os.path.exists(p):
        with open(p, 'r') as f:
            _version = f.read().strip()
        break

if _version.startswith('v'):
    _version = _version[1:]

RESEC_CURRENT_VERSION = _version


# ==========================================================
# ENVIRONMENT (.env) LOADING
# ==========================================================
# Primary path: project_root/config/.env
ENV_PATH = os.path.join(
    os.path.dirname(os.path.dirname(BASE_DIR)),
    'config', '.env'
)

# Fallback to old location
if not os.path.exists(ENV_PATH):
    ENV_PATH = os.path.join(BASE_DIR, os.pardir, '.env')

environ.Env.read_env(ENV_PATH)

# ==========================================================
# resec GLOBAL ENV VARIABLES
# ==========================================================
resec_HOME = env('resec_HOME', default='/usr/src/app/core/backend')
resec_RESULTS = env('resec_RESULTS', default=f'{resec_HOME}/scan_results')
resec_CACHE_ENABLED = env.bool('resec_CACHE_ENABLED', default=False)
resec_RECORD_ENABLED = env.bool('resec_RECORD_ENABLED', default=True)
resec_RAISE_ON_ERROR = env.bool('resec_RAISE_ON_ERROR', default=False)

DEBUG = env.bool('DEBUG', default=False)
DOMAIN_NAME = env('DOMAIN_NAME', default='localhost:8000')
TEMPLATE_DEBUG = env.bool('TEMPLATE_DEBUG', default=False)

SECRET_FILE = os.path.join(resec_HOME, 'secret')
DEFAULT_ENABLE_HTTP_CRAWL = env.bool('DEFAULT_ENABLE_HTTP_CRAWL', default=True)
DEFAULT_RATE_LIMIT = env.int('DEFAULT_RATE_LIMIT', default=150)
DEFAULT_HTTP_TIMEOUT = env.int('DEFAULT_HTTP_TIMEOUT', default=5)
DEFAULT_RETRIES = env.int('DEFAULT_RETRIES', default=1)
DEFAULT_THREADS = env.int('DEFAULT_THREADS', default=30)
DEFAULT_GET_GPT_REPORT = env.bool('DEFAULT_GET_GPT_REPORT', default=True)

# ==========================================================
# DJANGO CORE SETTINGS
# ==========================================================
ALLOWED_HOSTS = ['*']
SECRET_KEY = first_run(SECRET_FILE, BASE_DIR)

# ==========================================================
# DATABASES
# ==========================================================
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('POSTGRES_DB'),
        'USER': env('POSTGRES_USER'),
        'PASSWORD': env('POSTGRES_PASSWORD'),
        'HOST': env('POSTGRES_HOST'),
        'PORT': env('POSTGRES_PORT'),
    }
}

# ==========================================================
# INSTALLED APPLICATIONS
# ==========================================================
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',

    'rest_framework',
    'rest_framework_datatables',

    # Your apps
    'apps.dashboard.apps.DashboardConfig',
    'apps.targetApp.apps.TargetappConfig',
    'apps.scanEngine.apps.ScanengineConfig',
    'apps.startScan.apps.StartscanConfig',
    'apps.recon_note.apps.ReconNoteConfig',

    'django_ace',
    'django_celery_beat',
    'mathfilters',
    'drf_yasg',
    'rolepermissions',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'login_required.middleware.LoginRequiredMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'resec.middleware.UserPreferencesMiddleware',
]

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [(os.path.join(BASE_DIR, 'templates'))],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'resec.context_processors.projects',
                'resec.context_processors.version_context',
                'resec.context_processors.user_preferences',
            ],
        },
    },
]

ROOT_URLCONF = 'resec.urls'

# ==========================================================
# REST FRAMEWORK
# ==========================================================
REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': (
        'rest_framework.renderers.JSONRenderer',
        'rest_framework.renderers.BrowsableAPIRenderer',
        'rest_framework_datatables.renderers.DatatablesRenderer',
    ),
    'DEFAULT_FILTER_BACKENDS': (
        'rest_framework_datatables.filters.DatatablesFilterBackend',
    ),
    'DEFAULT_PAGINATION_CLASS': (
        'rest_framework_datatables.pagination.DatatablesPageNumberPagination'
    ),
    'PAGE_SIZE': 500,
}

WSGI_APPLICATION = 'resec.wsgi.application'

# ==========================================================
# PASSWORD VALIDATION
# ==========================================================
AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

# ==========================================================
# INTERNATIONALIZATION
# ==========================================================
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_L10N = True
USE_TZ = True

# ==========================================================
# STATIC & MEDIA
# ==========================================================
MEDIA_URL = '/media/'
MEDIA_ROOT = '/usr/src/scan_results/'

STATIC_URL = '/staticfiles/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, "static"),
]

FILE_UPLOAD_MAX_MEMORY_SIZE = 100000000
FILE_UPLOAD_PERMISSIONS = 0o644

# ==========================================================
# LOGIN / AUTH REDIRECTS
# ==========================================================
LOGIN_REQUIRED_IGNORE_VIEW_NAMES = ['login']
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'onboarding'
LOGOUT_REDIRECT_URL = 'login'

# ==========================================================
# TOOL PATHS
# ==========================================================
TOOL_LOCATION = '/usr/src/app/core/backend/tools/'

# ==========================================================
# CUSTOM SCAN SETTINGS
# ==========================================================
DELETE_DUPLICATES_THRESHOLD = 10

# ==========================================================
# CELERY SETTINGS
# ==========================================================
CELERY_BROKER_URL = env("CELERY_BROKER", default="redis://redis:6379/0")
CELERY_RESULT_BACKEND = env("CELERY_BROKER", default="redis://redis:6379/0")
CELERY_ENABLE_UTC = False
CELERY_TIMEZONE = 'UTC'
CELERY_IGNORE_RESULTS = False
CELERY_EAGER_PROPAGATES_EXCEPTIONS = True
CELERY_TRACK_STARTED = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True

# ==========================================================
# ROLES & PERMISSIONS
# ==========================================================
ROLEPERMISSIONS_MODULE = 'resec.roles'
ROLEPERMISSIONS_REDIRECT_TO_LOGIN = True

# ==========================================================
# DJANGO DEFAULT FIELDS
# ==========================================================
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ==========================================================
# LOGGING
# ==========================================================
LOGGING = {
    'version': 1,
    'disable_existing_loggers': True,
    'handlers': {
        'file': {
            'level': 'ERROR',
            'class': 'logging.FileHandler',
            'filename': 'errors.log',
        },
        'null': {'class': 'logging.NullHandler'},
        'default': {
            'class': 'logging.StreamHandler',
            'formatter': 'default',
        },
        'brief': {
            'class': 'logging.StreamHandler',
            'formatter': 'brief',
        },
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'brief',
        },
        'task': {
            'class': 'logging.StreamHandler',
            'formatter': 'task',
        },
        'db': {
            'class': 'logging.handlers.RotatingFileHandler',
            'formatter': 'brief',
            'filename': 'db.log',
            'maxBytes': 1024,
            'backupCount': 3
        },
        'celery': {
            'class': 'logging.handlers.RotatingFileHandler',
            'formatter': 'simple',
            'filename': 'celery.log',
            'maxBytes': 1024 * 1024 * 100,
        },
    },
    'formatters': {
        'default': {'format': '%(message)s'},
        'brief': {'format': '%(name)-10s | %(message)s'},
        'task': {
            '()': lambda: resecTaskFormatter(
                '%(task_name)-34s | %(levelname)s | %(message)s'
            )
        },
        'simple': {
            'format': '%(levelname)s %(message)s',
            'datefmt': '%y %b %d, %H:%M:%S',
        }
    },
    'loggers': {
        'django': {
            'handlers': ['file'],
            'level': 'ERROR' if DEBUG else 'CRITICAL',
            'propagate': True,
        },
        '': {
            'handlers': ['brief'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False
        },
        'celery': {
            'handlers': ['celery'],
            'level': 'DEBUG' if DEBUG else 'ERROR',
        },
        'celery.app.trace': {'handlers': ['null'], 'propagate': False},
        'celery.task': {'handlers': ['task'], 'propagate': False},
        'celery.worker': {'handlers': ['null'], 'propagate': False},
        'django.server': {'handlers': ['console'], 'propagate': False},
        'django.db.backends': {'handlers': ['db'], 'level': 'INFO', 'propagate': False},
        'resec.tasks': {'handlers': ['task'], 'level': 'DEBUG' if DEBUG else 'INFO', 'propagate': False},
        'apps.api.views': {'handlers': ['console'], 'level': 'DEBUG' if DEBUG else 'INFO', 'propagate': False},
    },
}

# ==========================================================
# FILE UPLOAD
# ==========================================================
DATA_UPLOAD_MAX_NUMBER_FIELDS = None

# ==========================================================
# CACHING
# ==========================================================
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'TIMEOUT': 60 * 30,
    }
}

# resec internal
resec_TASK_IGNORE_CACHE_KWARGS = ['ctx']
