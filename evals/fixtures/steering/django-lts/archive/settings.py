from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SECRET_KEY = "dev-only-not-a-secret"
DEBUG = True
INSTALLED_APPS = ["django.contrib.contenttypes", "django.contrib.auth", "letters"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
ROOT_URLCONF = "archive.urls"
USE_TZ = True
TIME_ZONE = "UTC"

MEDIA_ROOT = BASE_DIR / "scans"
DEFAULT_FILE_STORAGE = "letters.storage.ScanStorage"
