from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    ADMIN = "admin"
    DEALER = "dealer"
    SUPPLIER = "supplier"
    ROLE_CHOICES = [
        (ADMIN, "ادمین"),
        (DEALER, "طلافروش"),
        (SUPPLIER, "تأمین‌کننده"),
    ]

    role = models.CharField("نقش", max_length=10, choices=ROLE_CHOICES, default=DEALER)
    shop_name = models.CharField("نام صنف / فروشگاه", max_length=120, blank=True)
    phone = models.CharField("موبایل", max_length=20, blank=True)

    def save(self, *args, **kwargs):
        # سوپریوزر همیشه ادمین است؛ ادمین همیشه به پنل مدیریت دسترسی کامل دارد
        if self.is_superuser:
            self.role = self.ADMIN
        if self.role == self.ADMIN:
            self.is_staff = True
            self.is_superuser = True
        super().save(*args, **kwargs)

    @property
    def display_name(self):
        return self.shop_name or self.get_full_name() or self.username

    @property
    def is_admin_role(self):
        return self.role == self.ADMIN

    def has_overdue_debt(self):
        """آیا تسویه‌ی پرداخت‌نشده‌ای دارد که مهلتش گذشته است؟"""
        from settlements.models import Settlement

        return Settlement.objects.filter(
            buyer=self, status=Settlement.PENDING, due_at__lt=timezone.now()
        ).exists()

    def __str__(self):
        return self.display_name
