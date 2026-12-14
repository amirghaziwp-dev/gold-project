from django.conf import settings
from django.db import models


class Order(models.Model):
    BUY = "buy"
    SELL = "sell"
    SIDE_CHOICES = [(BUY, "خرید"), (SELL, "فروش")]

    OPEN = "open"
    DONE = "done"
    CANCELLED = "cancelled"
    STATUS_CHOICES = [(OPEN, "باز"), (DONE, "انجام‌شده"), (CANCELLED, "لغوشده")]

    INSTANT = "instant"
    CONDITIONAL = "conditional"
    STOCK = "stock"
    SOURCE_CHOICES = [(INSTANT, "فوری"), (CONDITIONAL, "شرطی"), (STOCK, "موجودی تأمین‌کننده")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                             related_name="orders", verbose_name="کاربر")
    product = models.ForeignKey("market.Product", on_delete=models.PROTECT, verbose_name="محصول")
    side = models.CharField("نوع", max_length=4, choices=SIDE_CHOICES)
    quantity = models.DecimalField("مقدار", max_digits=14, decimal_places=3)
    # برای سفارش فروش: چقدر هنوز فروخته نشده (موجودی قابل خرید)
    remaining = models.DecimalField("باقی‌مانده", max_digits=14, decimal_places=3, default=0)
    price = models.PositiveBigIntegerField("قیمت هنگام ثبت (تومان)")
    status = models.CharField("وضعیت", max_length=10, choices=STATUS_CHOICES, default=OPEN)
    source = models.CharField("منبع", max_length=12, choices=SOURCE_CHOICES, default=INSTANT)
    created_at = models.DateTimeField("زمان ثبت", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "سفارش"
        verbose_name_plural = "سفارش‌ها"

    def __str__(self):
        return f"{self.get_side_display()} {self.quantity} {self.product}"

    @property
    def filled(self):
        return self.quantity - self.remaining


class Trade(models.Model):
    """یک معامله‌ی انجام‌شده بین یک خریدار و یک فروشنده."""

    buyer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                              related_name="purchases", verbose_name="خریدار")
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT,
                               related_name="sales", verbose_name="فروشنده")
    product = models.ForeignKey("market.Product", on_delete=models.PROTECT, verbose_name="محصول")
    quantity = models.DecimalField("مقدار", max_digits=14, decimal_places=3)
    price = models.PositiveBigIntegerField("قیمت واحد (تومان)")
    total = models.PositiveBigIntegerField("مبلغ کل (تومان)")
    buy_order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="buy_trades")
    sell_order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="sell_trades")
    settlement = models.ForeignKey("settlements.Settlement", null=True, blank=True,
                                   on_delete=models.PROTECT, related_name="trades",
                                   verbose_name="تسویه")
    created_at = models.DateTimeField("زمان", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "معامله"
        verbose_name_plural = "معاملات"

    def __str__(self):
        return f"{self.buyer} ← {self.seller}: {self.quantity} {self.product}"


class ConditionalOrder(models.Model):
    """سفارش شرطی: وقتی قیمت به شرط رسید، سفارش خودکار ثبت می‌شود."""

    LTE = "lte"
    GTE = "gte"
    OPERATOR_CHOICES = [
        (LTE, "قیمت کمتر یا مساوی هدف شد"),
        (GTE, "قیمت بیشتر یا مساوی هدف شد"),
    ]

    ACTIVE = "active"
    EXECUTED = "executed"
    CANCELLED = "cancelled"
    STATUS_CHOICES = [(ACTIVE, "فعال"), (EXECUTED, "اجراشده"), (CANCELLED, "لغوشده")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                             related_name="conditional_orders", verbose_name="کاربر")
    product = models.ForeignKey("market.Product", on_delete=models.CASCADE, verbose_name="محصول")
    side = models.CharField("نوع", max_length=4, choices=Order.SIDE_CHOICES)
    operator = models.CharField("شرط", max_length=3, choices=OPERATOR_CHOICES)
    target_price = models.PositiveBigIntegerField("قیمت هدف (تومان)")
    quantity = models.DecimalField("مقدار", max_digits=14, decimal_places=3)
    status = models.CharField("وضعیت", max_length=10, choices=STATUS_CHOICES, default=ACTIVE)
    last_note = models.CharField("آخرین پیام سیستم", max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    executed_at = models.DateTimeField(null=True, blank=True)
    executed_price = models.PositiveBigIntegerField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "سفارش شرطی"
        verbose_name_plural = "سفارش‌های شرطی"

    def condition_met(self, price):
        if self.operator == self.LTE:
            return price <= self.target_price
        return price >= self.target_price

    def __str__(self):
        return f"شرطی {self.get_side_display()} {self.product}"
