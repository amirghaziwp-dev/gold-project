from datetime import datetime, time, timedelta

from django.conf import settings
from django.db.models import F
from django.utils import timezone

from .models import Settlement


def compute_due(trade_date):
    """مهلت: ساعت SETTLEMENT_DEADLINE_HOUR روز بعد از معامله"""
    due_day = trade_date + timedelta(days=1)
    naive = datetime.combine(due_day, time(settings.SETTLEMENT_DEADLINE_HOUR, 0))
    return timezone.make_aware(naive)


def attach_trade(trade):
    """معامله را به تسویه‌ی باز همان خریدار و فروشنده در همان روز اضافه می‌کند
    (اگر نبود، تسویه‌ی جدید می‌سازد). هر فروشنده تسویه‌ی جدا دارد."""
    today = timezone.localdate()
    settlement = Settlement.objects.filter(
        buyer=trade.buyer, seller=trade.seller, trade_date=today, status=Settlement.PENDING
    ).first()
    if settlement is None:
        settlement = Settlement.objects.create(
            buyer=trade.buyer, seller=trade.seller, trade_date=today,
            amount=0, due_at=compute_due(today),
        )
    Settlement.objects.filter(pk=settlement.pk).update(amount=F("amount") + trade.total)
    trade.settlement = settlement
    trade.save(update_fields=["settlement"])
    return settlement
