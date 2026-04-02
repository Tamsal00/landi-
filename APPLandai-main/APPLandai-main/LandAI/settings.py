from pathlib import Path
from google.oauth2 import service_account
import environ
import os

env = environ.Env()

# Leer el archivo .env
environ.Env.read_env()

SECRET_KEY= env('SECRET_KEY')
PASSWORD= env('PASSWORD')
DB_USER= env('DB_USER')
DB_AUTH= env('DB_AUTH')
HOST= env('HOST')
PORT= env('PORT')
DB_PROJECT_NAME= env('DB_PROJECT_NAME')
DB_PROJECT_USER= env('DB_PROJECT_USER')
DB_PROJECT_PASSWORD= env('DB_PROJECT_PASSWORD')
DB_PROJECT_HOST= env('DB_PROJECT_HOST')
DB_PROJECT_PORT= env('DB_PROJECT_PORT')
GOOGLE_CLIENT_ID = env('GOOGLE_CLIENT_ID')
GOOGLE_CLIENT_SECRET = env('GOOGLE_CLIENT_SECRET')
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = env('EMAIL_HOST', default='smtp.gmail.com')  # Proveedor SMTP
EMAIL_PORT = env.int('EMAIL_PORT', default=587)  # Puerto SMTP
EMAIL_USE_TLS = env.bool('EMAIL_USE_TLS', default=True)
EMAIL_HOST_USER = env('EMAIL_HOST_USER') 
EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD')  
GS_BUCKET_NAME = env('GS_BUCKET_NAME')
GS_PROJECT_ID = env('GS_PROJECT_ID')
DEFAULT_FILE_STORAGE = 'storages.backends.gcloud.GoogleCloudStorage'
GEE_SERVICE_ACCOUNT = 'applai@applandai.iam.gserviceaccount.com'
GEE_PRIVATE_KEY_FILE = '/home/asus/Escritorio/APPLandai/LandAI/applandai-bfadf43e8720.json'
GS_CREDENTIALS = service_account.Credentials.from_service_account_file(GEE_PRIVATE_KEY_FILE)
MEDIA_URL = f'https://storage.googleapis.com/{GS_BUCKET_NAME}/'
OPENROUTER_API_KEY = env("OPENROUTER_API_KEY")

BASE_DIR = Path(__file__).resolve().parent.parent

DEBUG = True

ALLOWED_HOSTS = ['127.0.0.1', 'localhost', 'https://applandai.onrender.com']

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.sites',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework.authtoken',
    'django.contrib.gis',
    'dj_rest_auth',
    'dj_rest_auth.registration',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    'corsheaders',
    'accounts',
    'leaflet',  
    'maps',
    'modules',
    'gee',
    'storages'
]

MIDDLEWARE = [
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'allauth.account.middleware.AccountMiddleware',
]

ROOT_URLCONF = 'LandAI.urls'
CORS_ALLOW_ALL_ORIGINS = True


TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / "templates"],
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

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
}

SIMPLE_JWT = {
    'USER_ID_FIELD': 'id',
    'AUTH_HEADER_TYPES': ('Bearer',),
}

REST_USE_JWT = True

AUTH_USER_MODEL = 'accounts.CustomUser'

SITE_ID = 1
EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': ['email', 'profile'],
        'AUTH_PARAMS': {'access_type': 'offline'},
        'APP': {
            'client_id': env('GOOGLE_CLIENT_ID'),
            'secret': env('GOOGLE_CLIENT_SECRET'),
            'key': ''
        }
    }
}

LEAFLET_CONFIG = {
    "DEFAULT_CENTER": (4.6097, -74.0817), # Bogotá
    "DEFAULT_ZOOM": 6,
    "MAX_ZOOM": 18,
    "MIN_ZOOM": 3,
    "TILES": "https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png",
}

CORS_ALLOW_ALL_ORIGINS = True
DATABASE_ROUTERS = ['LandAI.database_router.DataRouter']

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': env('DB_AUTH'),
        'USER': env('DB_USER'),
        'PASSWORD': env('PASSWORD'),
        'HOST': env('HOST'),
        'PORT': env('PORT'),
    },
    'data_project': {
        'ENGINE': 'django.contrib.gis.db.backends.postgis',  
        'NAME': env('DB_PROJECT_NAME'),
        'USER': env('DB_PROJECT_USER'),
        'PASSWORD': env('DB_PROJECT_PASSWORD'),
        'HOST': env('DB_PROJECT_HOST'),
        'PORT': env('DB_PROJECT_PORT'),
    },
}

AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]

LOGIN_REDIRECT_URL = 'http://127.0.0.1:3000/homepage'
LOGOUT_REDIRECT_URL = 'http://127.0.0.1:3000/'
FRONTEND_URL = "http://127.0.0.1:3000/"

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'

USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATIC_ROOT = os.path.join(BASE_DIR, 'staticfiles')
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

