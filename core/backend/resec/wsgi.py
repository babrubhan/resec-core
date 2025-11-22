"""
WSGI config for resec project.
"""

import os
from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'resec.settings')

application = get_wsgi_application()
