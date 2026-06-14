import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "deal_iq.settings")

app = Celery("deal_iq")

# Read CELERY_* settings from deal_iq/settings.py
app.config_from_object("django.conf:settings", namespace="CELERY")

# Find tasks.py in each app listed in INSTALLED_APPS
app.autodiscover_tasks()
