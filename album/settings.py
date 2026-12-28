import os
import sys
from pathlib import Path

from kitchen.locales import LANGUAGES as LANGUAGES

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv("LOCAL_DEV") == "1"
SECRET_KEY = "development-only" if DEBUG else os.environ["SECRET_KEY"]
ALLOWED_HOSTS = os.getenv("HOSTS", "localhost,127.0.0.1,[::1]").split(",")
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT = not DEBUG
SECURE_HSTS_SECONDS = 0 if DEBUG else 86400
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
LOGIN_URL = "/login/"
LOGIN_REDIRECT_URL = "/mine/"
LOGOUT_REDIRECT_URL = "/"
STATIC_ROOT = os.getenv("STATIC_ROOT", BASE_DIR / "staticfiles")
STATICFILES_DIRS = [BASE_DIR / "static"]
DATA_UPLOAD_MAX_MEMORY_SIZE = 12_000_000
FILE_UPLOAD_MAX_MEMORY_SIZE = 12_000_000


INSTALLED_APPS = [
    "kitchen",
    "django_countries",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "kitchen.language.LanguageMiddleware",
    "kitchen.middleware.guard",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "album.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.template.context_processors.i18n",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "album.wsgi.application"


# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "OPTIONS": {"transaction_mode": "IMMEDIATE", "timeout": 5},
        "NAME": os.getenv("DATABASE", BASE_DIR / "db.sqlite3"),
    }
}


# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = "en"
LANGUAGE_COOKIE_AGE = 365 * 86400
LANGUAGE_COOKIE_SECURE = not DEBUG
LANGUAGE_COOKIE_HTTPONLY = True
LANGUAGE_COOKIE_SAMESITE = "Lax"

TIME_ZONE = "UTC"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = "static/"

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# Never let disposable home pagination evict write-rate counters.
CACHES = {
    "default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"},
    "discovery": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "home-orders",
        "OPTIONS": {"MAX_ENTRIES": 512},
    },
}

# A private directory outside static files, or an explicitly configured S3 bucket.
PHOTO_ROOT = Path(
    os.getenv("PHOTO_ROOT", Path(DATABASES["default"]["NAME"]).resolve().parent / "data" / "photos")
)
PHOTO_BUCKET = os.getenv("PHOTO_BUCKET", "")
PHOTO_SOCKET = os.getenv("PHOTO_SOCKET", "")
PHOTO_RELAY = bool(PHOTO_SOCKET) or os.getenv("PHOTO_RELAY") == "1"
if PHOTO_RELAY and not PHOTO_BUCKET:
    raise ValueError("PHOTO_BUCKET is required for private photo relay")
PHOTO_ENDPOINT = os.getenv("PHOTO_ENDPOINT", "")
PHOTO_REGION = os.getenv("PHOTO_REGION", "auto")
PHOTO_STYLE = os.getenv("PHOTO_STYLE", "path")
PHOTO_PROJECT_CAP = int(os.getenv("PHOTO_PROJECT_CAP", "5500000000"))
PHOTO_CAP = int(os.getenv("PHOTO_CAP", "250000000"))
PHOTO_DAILY = int(os.getenv("PHOTO_DAILY", "40"))
PHOTO_ACCESS_KEY = os.getenv("PHOTO_ACCESS_KEY", "")
PHOTO_SECRET_KEY = os.getenv("PHOTO_SECRET_KEY", "")

DB_MAX_BYTES = int(os.getenv("DB_MAX_BYTES", "2000000000"))
PHOTO_MIN_FREE = int(os.getenv("PHOTO_MIN_FREE", "5000000000"))

if "test" in sys.argv:
    PHOTO_MIN_FREE = 0
    import tempfile

    _test_media = tempfile.TemporaryDirectory()
    PHOTO_BUCKET = PHOTO_ACCESS_KEY = PHOTO_SECRET_KEY = ""
    PHOTO_RELAY = False
    PHOTO_SOCKET = ""
    PHOTO_ROOT = Path(_test_media.name) / "photos"
    # Threaded image requests need independent connections like the running
    # service. Django otherwise shares a single SQLite in-memory connection
    # across live-server threads, including concurrent session reads.
    DATABASES["default"]["TEST"] = {"NAME": str(Path(_test_media.name) / "test.sqlite3")}


def cover_asset_headers(headers, path, url):
    # Long-lived only for pinned runtime/model bytes. The worker remains revalidatable.
    if url.startswith("/static/seg/") and url.endswith((".wasm", ".onnx", ".mjs", ".min.js")):
        headers["Cache-Control"] = "public, max-age=604800"


WHITENOISE_ADD_HEADERS_FUNCTION = cover_asset_headers
WHITENOISE_MIMETYPES = {".wasm": "application/wasm", ".mjs": "text/javascript"}

# Enable on the web process only when a separate, funded worker is available.
COVER_QUEUE = os.getenv("MAMA_COVER_QUEUE") == "1" and "test" not in sys.argv
COVER_DAILY_FEN = int(os.getenv("MAMA_COVER_DAILY_FEN", "0"))
COVER_RPM = int(os.getenv("MAMA_COVER_RPM", "12"))

SIGNUP_MAIL_SOCKET = os.getenv("SIGNUP_MAIL_SOCKET", "")
