from decimal import Decimal

_FA = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def to_fa(value):
    return str(value).translate(_FA)


def fmt_money(n):
    if n is None or n == "":
        return "—"
    return to_fa(f"{int(n):,}")


def fmt_qty(q):
    """مقدار را بدون صفرهای اضافه نشان می‌دهد: 12.500 -> 12.5"""
    q = Decimal(str(q))
    return format(q.normalize(), "f")
