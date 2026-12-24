SECRET_KEY = "dev-only-not-a-secret"
INSTALLED_APPS = ["django.contrib.contenttypes", "bookings"]
DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": "db.sqlite3"}}
USE_TZ = True
TIME_ZONE = "UTC"
ROOT_URLCONF = "clinic.urls"
