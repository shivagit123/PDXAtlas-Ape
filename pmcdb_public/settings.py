from pathlib import Path
import os
import sys
import environ

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Initialize django-environ
ENV_FILE = BASE_DIR / 'pmcdb_public' / '.env'
root = environ.Path(BASE_DIR)
env = environ.Env()
# Read .env file from pmcdb_public directory
environ.Env.read_env(ENV_FILE)



# SECURITY WARNING: keep the secret key used in production secret!
# SECRET_KEY is automatically generated when you run: python deployment/setup_environment.py
# 
# Quick setup:
#   python deployment/setup_environment.py
#
# Manual generation:
#   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
try:
    SECRET_KEY = env('SECRET_KEY')
except Exception:
    raise ValueError(
        "\n" + "="*70 + "\n"
        "❌ SECRET_KEY is missing!\n\n"
        "To fix this, run the setup script:\n"
        "   python deployment/setup_environment.py\n\n"
        "This will:\n"
        "  ✓ Detect your environment (local/test/production)\n"
        "  ✓ Create pmcdb_public/.env file\n"
        "  ✓ Generate a unique SECRET_KEY automatically\n\n"
        "See README.md or LOCAL_SETUP.md for complete setup instructions.\n"
        "="*70 + "\n"
    )

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['*'])


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'crispy_forms',  # form rendering
    'bootstrap4',  # layout
    'crispy_bootstrap4', # crispy form
    'django_tables2',  # table rendering
    'django_filters',  # filtering on tables
    'clinical',
    'pdx',
    'experiments',
    'index',
    'mutations',
    'dal',
    'dal_select2',

    
]

CRISPY_TEMPLATE_PACK = 'bootstrap4'

DJANGO_TABLES2_TEMPLATE = 'django_tables2/bootstrap4.html'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'pmcdb_public.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [os.path.join(BASE_DIR, 'templates/')],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'pmcdb_public.wsgi.application'

# SECURITY WARNING: don't run with debug turned on in production! 
# DEBUG is read from .env file (set by deployment/setup_environment.py)
# Defaults to False (production) for security
DEBUG = env.bool('DEBUG', default=False)

# Database
# https://docs.djangoproject.com/en/3.1/ref/settings/#databases
# Database configuration is read from .env file (set by deployment/setup_environment.py)
DATABASES = {
    'default': {
        'ENGINE': env('DATABASE_ENGINE', default='django.db.backends.mysql'),
        'NAME': env('DATABASE_NAME', default='pmcdb_dev'),
        'USER': env('DATABASE_USER', default='root'),
        'PASSWORD': env('DATABASE_PASSWORD', default=''),
        'HOST': env('DATABASE_HOST', default='127.0.0.1'),
        'PORT': env('DATABASE_PORT', default='3306'),
    }
}


AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


LANGUAGE_CODE = 'en-au'

TIME_ZONE = 'Australia/Melbourne'

USE_I18N = True

USE_L10N = True

USE_TZ = True

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

DATE_INPUT_FORMATS = [
    '%d-%m-%Y',
    '%d/%m/%Y',
    '%Y-%m-%d',
]


# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'

# Static files directories for development
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, 'static'),
]

# Static root for production (where collectstatic collects files)
# Run: python manage.py collectstatic to collect all static files
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')

# Media files (user uploads)
MEDIA_URL = '/media/'
MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
