import datetime

from django import template
from django.utils import timezone

from core import formats, jalali

register = template.Library()


@register.filter
def fa(value):
    """ارقام لاتین -> فارسی"""
    return formats.to_fa(value)


@register.filter
def money(value):
    return formats.fmt_money(value)


@register.filter
def qty(value):
    if value is None:
        return "—"
    return formats.to_fa(formats.fmt_qty(value))


@register.filter
def jdate(value):
    if not value:
        return "—"
    if isinstance(value, datetime.datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        value = value.date()
    return formats.to_fa(jalali.format_jalali(value))


@register.filter
def jdatetime(value):
    if not value:
        return "—"
    if isinstance(value, datetime.datetime):
        if timezone.is_aware(value):
            value = timezone.localtime(value)
        return formats.to_fa(f"{jalali.format_jalali(value.date())} - {value:%H:%M}")
    return jdate(value)
