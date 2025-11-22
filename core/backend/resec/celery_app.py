import os
import django
from celery import Celery
from celery.signals import setup_logging

# Ensure Django settings are loaded before Celery initializes
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'resec.settings')
django.setup()

# --------------------------------------------------------
# Celery App Initialization
# --------------------------------------------------------
app = Celery('resec')

# Load CELERY_* settings from Django
app.config_from_object('django.conf:settings', namespace='CELERY')

# Autodiscover tasks from all installed Django apps
app.autodiscover_tasks()


# --------------------------------------------------------
# Logging Configuration
# --------------------------------------------------------
@setup_logging.connect
def config_loggers(*args, **kwargs):
    from logging.config import dictConfig
    from django.conf import settings

    # Use Django's LOGGING config for Celery as well
    dictConfig(settings.LOGGING)
