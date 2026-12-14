from django.contrib.auth import get_user_model

from .models import Notification


def notify(user, message, url=""):
    Notification.objects.create(user=user, message=message[:300], url=url)


def notify_admins(message, url=""):
    User = get_user_model()
    for admin_user in User.objects.filter(role="admin", is_active=True):
        notify(admin_user, message, url)
