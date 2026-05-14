"""
WSGI config for DealIQ project.

"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'DealIQ.settings')

application = get_wsgi_application()
