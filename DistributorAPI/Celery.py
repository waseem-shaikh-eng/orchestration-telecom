from __future__ import absolute_import, unicode_literals
import os
from celery import Celery
from django.conf import settings

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'DistributorAPI.settings')

os.environ.setdefault('FORKED_BY_MULTIPROCESSING', '1')

app = Celery('DistributorAPI')

app.config_from_object(settings, namespace='CELERY')

app.conf.enable_utc = True

app.autodiscover_tasks()
