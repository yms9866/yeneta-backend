import os
from celery import Celery
from celery.schedules import crontab

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

app = Celery('yeneta')
app.config_from_object('django.conf:settings', namespace='CELERY')
app.autodiscover_tasks()

# Celery Beat Schedule for periodic tasks
app.conf.beat_schedule = {
    'send-session-reminders-every-5-minutes': {
        'task': 'bookings.tasks.send_session_reminders',
        'schedule': crontab(minute='*/5'),
    },
    'check-expired-sessions-daily': {
        'task': 'bookings.tasks.check_expired_sessions',
        'schedule': crontab(hour=0, minute=0),
    },
}
