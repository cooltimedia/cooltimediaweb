from .base import *
from decouple import config
from pathlib import Path

DEBUG = False

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = config("SECRET_KEY")

# SECURITY WARNING: define the correct hosts in production!
ALLOWED_HOSTS = ['35.237.160.207','cooltimedia.com','https://cooltimedia.com/','http://cooltimedia.com/']

CSRF_TRUSTED_ORIGINS = [
    'https://www.cooltimedia.com',
    'https://cooltimedia.com',
]

STATICFILES_DIRS = [
    BASE_DIR / "static",
]

STATIC_ROOT = PROJECT_DIR / "static"
STATIC_URL = "/static/"

MEDIA_ROOT = PROJECT_DIR / "media"
MEDIA_URL = "/media/"

# Analytics: the production GTM container, loaded only for the domains in
# ANALYTICS_ALLOWED_HOSTS (base.py), never in Wagtail previews.
GTM_CONTAINER_ID = config("GTM_CONTAINER_ID", default="GTM-MDP4KRH4")
ANALYTICS_ENABLED = config("ANALYTICS_ENABLED", default=True, cast=bool)

# ManifestStaticFilesStorage is recommended in production, to prevent
# outdated JavaScript / CSS assets being served from cache
# (e.g. after a Wagtail upgrade).
# See https://docs.djangoproject.com/en/6.0/ref/contrib/staticfiles/#manifeststaticfilesstorage
# STORAGES["staticfiles"]["BACKEND"] = "django.contrib.staticfiles.storage.ManifestStaticFilesStorage"
