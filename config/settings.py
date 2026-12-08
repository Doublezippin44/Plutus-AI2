import os
import re
from urllib.parse import parse_qs, unquote, urlsplit
from pathlib import Path
from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
# Real deployment secrets come from environment variables; local .env is optional.
# load_dotenv does not overwrite existing environment variables.
load_dotenv(BASE_DIR / ".env")
load_dotenv(BASE_DIR / "config" / ".env")

DEBUG = os.getenv("DEBUG", "False").strip().lower() in {"true", "1", "yes"}
SECRET_KEY = os.getenv("SECRET_KEY", "").strip()
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "django-insecure-local-development-only"
    else:
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured(
            "SECRET_KEY must be set in the server environment for production."
        )

ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "127.0.0.1,localhost,plutus-ai.onrender.com").split(",")

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'assistant',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware', # Add this for production static files
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'config'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.getenv('SQLITE_DATABASE_PATH') or BASE_DIR / 'db.sqlite3',
    }
}

# A separate, unexposed PostgreSQL schema for real deployments. Keep SQLite
# available for local development and installation tests.
database_url = os.getenv("PLUTUS_DATABASE_URL", "").strip()
if database_url:
    try:
        db = urlsplit(database_url)
        db_port = db.port
    except ValueError:
        raise ImproperlyConfigured("Invalid PLUTUS_DATABASE_URL.") from None
    schema = os.getenv("PLUTUS_DB_SCHEMA", "plutus_app")
    if not re.fullmatch(r"[a-z][a-z0-9_]{0,62}", schema) or schema in {"public", "information_schema"} or schema.startswith("pg_"):
        raise ImproperlyConfigured("Set PLUTUS_DB_SCHEMA to a dedicated private schema.")
    if (db.scheme not in {"postgres", "postgresql"} or not db.hostname
            or not db.username or not db.password or not db.path.strip("/") or db.fragment):
        raise ImproperlyConfigured("PLUTUS_DATABASE_URL must identify a PostgreSQL database and role.")
    query = parse_qs(db.query, keep_blank_values=True)
    if set(query) - {"sslmode"}:
        raise ImproperlyConfigured("PLUTUS_DATABASE_URL supports only the sslmode query parameter.")
    ssl_modes = query.get("sslmode", ["require"])
    if len(ssl_modes) != 1 or ssl_modes[0] not in {"require", "verify-ca", "verify-full"}:
        raise ImproperlyConfigured("The PostgreSQL connection must require TLS.")
    DATABASES["default"] = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(db.path.removeprefix("/")),
        "HOST": db.hostname,
        "PORT": db_port or 5432,
        "USER": unquote(db.username),
        "PASSWORD": unquote(db.password),
        "DISABLE_SERVER_SIDE_CURSORS": True,
        "OPTIONS": {"options": f"-c search_path={schema}", "sslmode": ssl_modes[0], "connect_timeout": 8},
    }

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'home'
LOGOUT_REDIRECT_URL = 'login'
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

CHAT_MAX_MESSAGE_LENGTH = 4000
CHAT_REQUESTS_PER_MINUTE = 10

# Render terminates HTTPS at its trusted reverse proxy. Do not enable this
# proxy header on other hosts unless their proxy overwrites it.
if os.getenv("RENDER") == "true":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
