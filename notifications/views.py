from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import Notification


@login_required
def notification_list(request):
    items = list(Notification.objects.filter(user=request.user)[:100])
    # بعد از نمایش، همه را خوانده‌شده می‌کنیم (لیست بالا قبلا خوانده شده است)
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return render(request, "notifications/list.html", {"items": items})
