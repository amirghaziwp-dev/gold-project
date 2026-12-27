import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# ---------- امنیت ----------
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only-insecure-key-change-me")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")

# ---------- اپ‌ها ----------
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # اپ‌های پروژه
    "core",
    "accounts",
    "market",
    "orders",
    "settlements",
    "reports",
    "notifications",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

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
                "notifications.context.banner",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# ---------- دیتابیس ----------
# پیش‌فرض پروژه MySQL/MariaDB است. برای تست محلی بدون MySQL می‌توان
# DB_ENGINE=sqlite گذاشت؛ تنظیمات MySQL را می‌توان با متغیر محیطی عوض کرد.
DB_ENGINE = os.environ.get("DB_ENGINE", "mysql").strip().lower()
if DB_ENGINE == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.mysql",
            "NAME": os.environ.get("DB_NAME", "gold_project"),
            "USER": os.environ.get("DB_USER", "root"),
            "PASSWORD": os.environ.get("DB_PASSWORD", ""),
            "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("DB_PORT", "3306"),
            "OPTIONS": {"charset": "utf8mb4"},
        }
    }

AUTH_USER_MODEL = "accounts.User"
LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "market:table"
LOGOUT_REDIRECT_URL = "accounts:login"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
]

# ---------- زبان و زمان ----------
LANGUAGE_CODE = "fa"
TIME_ZONE = "Asia/Tehran"
USE_I18N = True
USE_TZ = True

# ---------- فایل‌ها ----------
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"
# رسیدها داخل MEDIA_ROOT ذخیره می‌شوند ولی مستقیم سرو نمی‌شوند؛
# فقط از طریق view با بررسی دسترسی (settlements:proof_file)
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------- تنظیمات اختصاصی پلتفرم ----------
# آدرس API قیمت طلا. خروجی باید JSON باشد، مثلا:
#   {"melted": 3500000, "emami": 42000000}   یا   {"prices": {"melted": 3500000}}
# کلیدها باید با «کد API» هر محصول (در پنل مدیریت) یکی باشند.
PRICE_API_URL = os.environ.get("PRICE_API_URL", "")
PRICE_API_TIMEOUT = 10

# مهلت تسویه: ساعت ۱۰ صبح روز بعد از معامله
SETTLEMENT_DEADLINE_HOUR = 10

# حداکثر حجم رسید (مگابایت)
MAX_RECEIPT_MB = 5
