from django.conf import settings
from django.db import models


class Notification(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="notifications", verbose_name="کاربر")
    message = models.CharField("پیام", max_length=300)
    url = models.CharField("لینک", max_length=200, blank=True)
    is_read = models.BooleanField("خوانده‌شده", default=False)
    created_at = models.DateTimeField("زمان", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "اعلان"
        verbose_name_plural = "اعلان‌ها"

    def __str__(self):
        return self.message[:50]
