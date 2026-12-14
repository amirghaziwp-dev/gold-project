from decimal import Decimal

from django.db import transaction
from django.db.models import Sum
from django.urls import reverse
from django.utils import timezone

from core.formats import fmt_money, fmt_qty
from market.models import MarketState, Product
from notifications.utils import notify
from settlements.services import attach_trade

from .models import ConditionalOrder, Order, Trade


class OrderError(Exception):
    """خطایی که پیامش مستقیم به کاربر نشان داده می‌شود."""


def available_supply(product, exclude_user=None):
    """مجموع موجودی قابل خرید (پیشنهادهای فروش باز)"""
    qs = Order.objects.filter(side=Order.SELL, status=Order.OPEN,
                              product=product, remaining__gt=0)
    if exclude_user is not None:
        qs = qs.exclude(user=exclude_user)
    return qs.aggregate(total=Sum("remaining"))["total"] or Decimal("0")


def _check_common(product, quantity, need_open=True):
    if not product.is_active:
        raise OrderError("این محصول فعال نیست.")
    if need_open and not MarketState.get().is_open:
        raise OrderError("بازار در حال حاضر بسته است.")
    price = product.current_price()
    if price is None:
        raise OrderError("برای این محصول هنوز قیمتی ثبت نشده است.")
    try:
        qty = product.validate_quantity(quantity)
    except ValueError as exc:
        raise OrderError(str(exc))
    return price, qty


def place_buy(user, product, quantity, source=Order.INSTANT):
    """خرید فوری با قیمت جدول. از قدیمی‌ترین پیشنهادهای فروش (FIFO) پر می‌شود.
    اگر موجودی کافی نباشد، سفارش کلا رد می‌شود. هر فروشنده یک معامله‌ی جدا (و تسویه‌ی جدا) دارد."""
    if user.role != "dealer":
        raise OrderError("فقط طلافروشان می‌توانند خرید ثبت کنند.")
    if user.has_overdue_debt():
        raise OrderError("شما تسویه‌ی معوق دارید. تا تسویه‌ی آن، ثبت سفارش ممکن نیست.")

    with transaction.atomic():
        price, qty = _check_common(product, quantity)
        offers = list(
            Order.objects.select_for_update()
            .filter(side=Order.SELL, status=Order.OPEN, product=product, remaining__gt=0)
            .exclude(user=user)
            .order_by("created_at", "id")
        )
        total_available = sum((o.remaining for o in offers), Decimal("0"))
        if total_available < qty:
            raise OrderError(
                f"موجودی کافی نیست. موجودی قابل خرید: {fmt_qty(total_available)} {product.get_unit_display()}"
            )

        buy_order = Order.objects.create(
            user=user, product=product, side=Order.BUY, quantity=qty,
            remaining=0, price=price, status=Order.DONE, source=source,
        )
        left = qty
        trades = []
        for offer in offers:
            if left <= 0:
                break
            take = min(left, offer.remaining)
            amount = int((take * price).quantize(Decimal("1")))
            trade = Trade.objects.create(
                buyer=user, seller=offer.user, product=product, quantity=take,
                price=price, total=amount, buy_order=buy_order, sell_order=offer,
            )
            attach_trade(trade)
            offer.remaining -= take
            if offer.remaining <= 0:
                offer.status = Order.DONE
            offer.save(update_fields=["remaining", "status"])
            left -= take
            trades.append(trade)

    unit = product.get_unit_display()
    for trade in trades:
        url = reverse("settlements:detail", args=[trade.settlement_id])
        notify(trade.seller,
               f"{user.display_name} مقدار {fmt_qty(trade.quantity)} {unit} {product.name} "
               f"به مبلغ {fmt_money(trade.total)} تومان از شما خرید.", url)
    sellers = "، ".join(sorted({t.seller.display_name for t in trades}))
    notify(user,
           f"خرید {fmt_qty(qty)} {unit} {product.name} با قیمت {fmt_money(price)} انجام شد (فروشنده: {sellers}). "
           f"پرداخت هر فروشنده را در بخش تسویه‌ها تا مهلت مقرر انجام دهید.",
           reverse("settlements:list"))
    return buy_order, trades


def place_sell(user, product, quantity, source=None):
    """ثبت پیشنهاد فروش (طلافروش) یا موجودی (تأمین‌کننده). قیمت معامله هنگام تطبیق از جدول گرفته می‌شود."""
    if user.role not in ("dealer", "supplier"):
        raise OrderError("شما اجازه‌ی ثبت فروش ندارید.")
    if user.role == "dealer" and user.has_overdue_debt():
        raise OrderError("شما تسویه‌ی معوق دارید. تا تسویه‌ی آن، ثبت سفارش ممکن نیست.")

    # تأمین‌کننده می‌تواند قبل از باز شدن بازار هم موجودی بگذارد
    price, qty = _check_common(product, quantity, need_open=(user.role != "supplier"))
    if source is None:
        source = Order.STOCK if user.role == "supplier" else Order.INSTANT
    return Order.objects.create(
        user=user, product=product, side=Order.SELL, quantity=qty,
        remaining=qty, price=price, status=Order.OPEN, source=source,
    )


def cancel_order(user, order):
    if order.user_id != user.id and not user.is_admin_role:
        raise OrderError("دسترسی ندارید.")
    if order.side != Order.SELL or order.status != Order.OPEN:
        raise OrderError("فقط پیشنهاد فروش باز قابل لغو است.")
    order.status = Order.CANCELLED
    order.save(update_fields=["status"])
    return order


def run_conditionals(product):
    """سفارش‌های شرطی فعال آن محصول را با قیمت فعلی بررسی و در صورت برقراری شرط اجرا می‌کند."""
    price = product.current_price()
    if price is None:
        return 0
    executed = 0
    pending = ConditionalOrder.objects.filter(product=product, status=ConditionalOrder.ACTIVE)
    for cond in pending.select_related("user"):
        if not cond.condition_met(price):
            continue
        try:
            if cond.side == Order.BUY:
                place_buy(cond.user, product, cond.quantity, source=Order.CONDITIONAL)
            else:
                place_sell(cond.user, product, cond.quantity, source=Order.CONDITIONAL)
        except OrderError as exc:
            # مثلا بازار بسته یا موجودی کم است؛ فعال می‌ماند تا تغییر بعدی قیمت
            cond.last_note = str(exc)[:200]
            cond.save(update_fields=["last_note"])
            continue
        cond.status = ConditionalOrder.EXECUTED
        cond.executed_at = timezone.now()
        cond.executed_price = price
        cond.last_note = ""
        cond.save(update_fields=["status", "executed_at", "executed_price", "last_note"])
        notify(cond.user,
               f"سفارش شرطی {cond.get_side_display()} {product.name} با قیمت {fmt_money(price)} اجرا شد.",
               reverse("orders:list"))
        executed += 1
    return executed


def run_all_conditionals():
    return sum(run_conditionals(p) for p in Product.objects.filter(is_active=True))
