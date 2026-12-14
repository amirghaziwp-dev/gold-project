from decimal import Decimal

from django.conf import settings
from django.db import models


class Product(models.Model):
    GRAM = "gram"
    PIECE = "piece"
    UNIT_CHOICES = [(GRAM, "گرم"), (PIECE, "عدد")]

    name = models.CharField("نام محصول", max_length=80)
    unit = models.CharField("واحد", max_length=10, choices=UNIT_CHOICES, default=GRAM)
    api_code = models.CharField(
        "کد API", max_length=50, blank=True,
        help_text="کلید این محصول در پاسخ JSON ای‌پی‌آی قیمت (اختیاری)",
    )
    is_active = models.BooleanField("فعال", default=True)
    sort_order = models.PositiveIntegerField("ترتیب نمایش", default=0)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "محصول"
        verbose_name_plural = "محصولات"

    def __str__(self):
        return self.name

    @property
    def step(self):
        return "0.001" if self.unit == self.GRAM else "1"

    def current_price(self):
        last = self.prices.first()
        return last.price if last else None

    def price_info(self):
        rows = list(self.prices.all()[:2])
        cur = rows[0].price if rows else None
        prev = rows[1].price if len(rows) > 1 else None
        if cur is None:
            direction, diff = "none", 0
        elif prev is None or cur == prev:
            direction, diff = "same", 0
        elif cur > prev:
            direction, diff = "up", cur - prev
        else:
            direction, diff = "down", prev - cur
        return {
            "price": cur,
            "prev": prev,
            "direction": direction,
            "diff": diff,
            "updated": rows[0].created_at if rows else None,
        }

    def validate_quantity(self, qty):
        """مقدار را بررسی می‌کند و به Decimal با ۳ رقم اعشار برمی‌گرداند."""
        qty = Decimal(str(qty))
        if qty <= 0:
            raise ValueError("مقدار باید بزرگ‌تر از صفر باشد.")
        if self.unit == self.PIECE and qty != qty.to_integral_value():
            raise ValueError("مقدار این محصول باید عدد صحیح باشد.")
        return qty.quantize(Decimal("0.001"))


class Price(models.Model):
    MANUAL = "manual"
    API = "api"
    SOURCE_CHOICES = [(MANUAL, "دستی (ادمین)"), (API, "API")]

    product = models.ForeignKey(Product, on_delete=models.CASCADE,
                                related_name="prices", verbose_name="محصول")
    price = models.PositiveBigIntegerField("قیمت (تومان)")
    source = models.CharField("منبع", max_length=10, choices=SOURCE_CHOICES, default=MANUAL)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL, verbose_name="تغییر داده‌شده توسط")
    created_at = models.DateTimeField("زمان", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "قیمت"
        verbose_name_plural = "تاریخچه‌ی قیمت‌ها"

    def __str__(self):
        return f"{self.product} - {self.price}"


class MarketState(models.Model):
    """وضعیت باز/بسته بودن بازار (فقط یک رکورد)."""

    is_open = models.BooleanField("بازار باز است", default=False)
    updated_at = models.DateTimeField("آخرین تغییر", auto_now=True)
    updated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                   on_delete=models.SET_NULL)

    class Meta:
        verbose_name = "وضعیت بازار"
        verbose_name_plural = "وضعیت بازار"

    @classmethod
    def get(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj

    def __str__(self):
        return "باز" if self.is_open else "بسته"
