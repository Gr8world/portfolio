"""
Django settings for startup_site project.

Production-ready configuration with support for PostgreSQL (Neon.tech),
Zoho Mail SMTP, environment variables, and static/media files.
"""

import os
from pathlib import Path
from urllib.parse import urlparse
from dotenv import load_dotenv
from django.core.exceptions import ImproperlyConfigured

# Load environment variables from .env file
load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Production-safe defaults. Configure SECRET_KEY and DEBUG in Render environment variables.
DEBUG = os.getenv("DEBUG", "False").lower() in ("true", "1", "yes")
SECRET_KEY = os.getenv("SECRET_KEY")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "local-development-only-insecure-key"
    else:
        raise ImproperlyConfigured("SECRET_KEY must be configured in the environment.")

ALLOWED_HOSTS = [
    "www.arbeox.in",
    "arbeox.in",
    "aaizy.onrender.com",
    "localhost",
    "127.0.0.1",
]
RENDER_EXTERNAL_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)

CSRF_TRUSTED_ORIGINS = [
    "https://arbeox.in",
    "https://www.arbeox.in",
]

# Application definition
INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Third party
    "leaflet",
    "cloudinary_storage",
    "cloudinary",
    # Local apps
    "core",
]

LEAFLET_CONFIG = {
    "DEFAULT_CENTER": (30.3753, 69.3451),
    "DEFAULT_ZOOM": 6,
    "DEFAULT_PRECISION": 6,
}

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "startup_site.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "core.context_processors.site_content",
            ],
        },
    },
]

WSGI_APPLICATION = "startup_site.wsgi.application"

# ==============================================================================
# DATABASE CONFIGURATION (Neon.tech PostgreSQL - arbeox_db)
# ==============================================================================

DATABASE_URL = os.getenv("DATABASE_URL")

if DATABASE_URL:
    tmpPostgres = urlparse(DATABASE_URL)
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": tmpPostgres.path.lstrip("/"),
            "USER": tmpPostgres.username,
            "PASSWORD": tmpPostgres.password,
            "HOST": tmpPostgres.hostname,
            "PORT": tmpPostgres.port or "5432",
            "OPTIONS": {
                "sslmode": os.getenv("DB_SSLMODE", "require"),
            },
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("DB_NAME", "arbeox_db"),
            "USER": os.getenv("DB_USER"),
            "PASSWORD": os.getenv("DB_PASSWORD"),
            "HOST": os.getenv("DB_HOST"),
            "PORT": os.getenv("DB_PORT", "5432"),
            "OPTIONS": {
                "sslmode": "require",
            },
        }
    }

# ==============================================================================

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"
    },
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Internationalization
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# The project-level static directory is optional; app-level static files
# (for example core/static/core/...) are still discovered by Django.
STATICFILES_DIRS = [BASE_DIR / "static"] if (BASE_DIR / "static").is_dir() else []

# Persistent media storage: configure CLOUDINARY_URL on Render.
# Local development uses filesystem storage when Cloudinary is not configured.
CLOUDINARY_URL = os.getenv("CLOUDINARY_URL", "").strip()
if CLOUDINARY_URL:
    STORAGES = {
        "default": {"BACKEND": "cloudinary_storage.storage.MediaCloudinaryStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }
else:
    STORAGES = {
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
    }

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# Default primary key field type
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Custom dashboard authentication
LOGIN_URL = "/dashboard/login/"
LOGIN_REDIRECT_URL = "/dashboard/"
LOGOUT_REDIRECT_URL = "/dashboard/login/"

# ==============================================================================
# EMAIL CONFIGURATION (Zoho Mail API over HTTPS / port 443)
# ==============================================================================
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "shoaib@arbeox.in")
SERVER_EMAIL = DEFAULT_FROM_EMAIL

CONTACT_NOTIFICATION_EMAILS = os.getenv(
    "CONTACT_NOTIFICATION_EMAILS",
    "contact@arbeox.in,imam@arbeox.in",
)

# Optional Brevo HTTPS API transport. Every sender used below must be
# verified in Brevo before it can send mail.
BREVO_API_KEY = os.getenv("BREVO_API_KEY", "").strip()
if BREVO_API_KEY:
    EMAIL_BACKEND = "anymail.backends.brevo.EmailBackend"
    ANYMAIL = {"BREVO_API_KEY": BREVO_API_KEY}

# Map each notification inbox to its own verified Brevo sender identity.
# Keys are notification recipients; values are verified sender addresses.
CONTACT_NOTIFICATION_SENDER_MAP = {
    address.strip().lower(): sender.strip()
    for address, sender in (
        item.split("=", 1)
        for item in os.getenv(
            "CONTACT_NOTIFICATION_SENDER_MAP",
            "contact@arbeox.in=shoaib@arbeox.in,imam@arbeox.in=imam@arbeox.in",
        ).split(",")
        if "=" in item
    )
}

# Zoho India OAuth and Mail API endpoints.
ZOHO_ACCOUNTS_BASE_URL = os.getenv(
    "ZOHO_ACCOUNTS_BASE_URL",
    "https://accounts.zoho.in",
).rstrip("/")
ZOHO_MAIL_API_BASE_URL = os.getenv(
    "ZOHO_MAIL_API_BASE_URL",
    "https://mail.zoho.in/api",
).rstrip("/")

# Add these values as Render Environment Variables after creating
# a Zoho OAuth client and generating a refresh token with Mail API scopes.
ZOHO_MAIL_CLIENT_ID = os.getenv("ZOHO_MAIL_CLIENT_ID", "")
ZOHO_MAIL_CLIENT_SECRET = os.getenv("ZOHO_MAIL_CLIENT_SECRET", "")
ZOHO_MAIL_REFRESH_TOKEN = os.getenv("ZOHO_MAIL_REFRESH_TOKEN", "")
ZOHO_MAIL_ACCOUNT_ID = os.getenv("ZOHO_MAIL_ACCOUNT_ID", "")

# Previous Zoho SMTP configuration retained but disabled.
# Render Free blocks outbound SMTP ports 25, 465 and 587.
# EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
# EMAIL_HOST = "smtp.zoho.in"
# EMAIL_PORT = 587
# EMAIL_USE_TLS = True
# EMAIL_USE_SSL = False
# EMAIL_TIMEOUT = 8
# EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "shoaib@arbeox.in")
# EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")

# HTTPS and browser security settings (Render terminates TLS at its proxy).
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = not DEBUG
CSRF_COOKIE_SECURE = not DEBUG
SESSION_COOKIE_SECURE = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
X_FRAME_OPTIONS = "DENY"
if not DEBUG:
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
