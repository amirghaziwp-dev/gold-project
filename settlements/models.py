from django.conf import settings
from django.db import models
from django.utils import timezone


class Settlement(models.Model):
    """تسویه‌ی یک خریدار با یک فروشنده (برای معاملات یک روز)."""

    PENDING = "pending"
    PAID = "paid"
    SETTLED = "settled"
    DISPUTED = "disputed"
    STATUS_CHOICES = [
        (PENDING, "در انتظار پرداخت"),
        (PAID, "پرداخت‌شده (منتظر تأیید فروشنده)"),
        (SETTLED, "تسویه‌شده"),
        (DISPUTED, "مورد اختلاف"),
    ]

    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                              related_name="debts", verbose_name="خریدار (بدهکار)")
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                               related_name="credits", verbose_name="فروشنده (بستانکار)")
    trade_date = models.DateField("روز معامله")
    amount = models.PositiveBigIntegerField("مبلغ (تومان)", default=0)
    due_at = models.DateTimeField("مهلت پرداخت")
    status = models.CharField("وضعیت", max_length=10, choices=STATUS_CHOICES, default=PENDING)
    note = models.TextField("یادداشت", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "تسویه"
        verbose_name_plural = "تسویه‌ها"

    def __str__(self):
        return f"تسویه #{self.pk}: {self.buyer} ← {self.seller}"

    @property
    def is_overdue(self):
        return self.status == self.PENDING and self.due_at < timezone.now()


class PaymentProof(models.Model):
    settlement = models.ForeignKey(Settlement, on_delete=models.CASCADE,
                                   related_name="proofs", verbose_name="تسویه")
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                                    verbose_name="آپلودکننده")
    tracking_code = models.CharField("کد پیگیری", max_length=64, blank=True)
    image = models.FileField("تصویر رسید", upload_to="receipts/%Y/%m/", blank=True)
    created_at = models.DateTimeField("زمان", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "رسید پرداخت"
        verbose_name_plural = "رسیدهای پرداخت"

    def __str__(self):
        return f"رسید تسویه #{self.settlement_id}"
