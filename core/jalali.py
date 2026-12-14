"""تبدیل تاریخ میلادی و شمسی (بدون کتابخانه‌ی خارجی)."""
import datetime

JALALI_MONTHS = [
    "فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
    "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند",
]

_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")


def gregorian_to_jalali(gy, gm, gd):
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = (355666 + (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100)
            + ((gy2 + 399) // 400) + gd + g_d_m[gm - 1])
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + (days // 31)
        jd = 1 + (days % 31)
    else:
        jm = 7 + ((days - 186) // 30)
        jd = 1 + ((days - 186) % 30)
    return jy, jm, jd


def jalali_to_gregorian(jy, jm, jd):
    jy += 1595
    days = -355668 + (365 * jy) + ((jy // 33) * 8) + (((jy % 33) + 3) // 4) + jd
    if jm < 7:
        days += (jm - 1) * 31
    else:
        days += ((jm - 7) * 30) + 186
    gy = 400 * (days // 146097)
    days %= 146097
    if days > 36524:
        days -= 1
        gy += 100 * (days // 36524)
        days %= 36524
        if days >= 365:
            days += 1
    gy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        gy += (days - 1) // 365
        days = (days - 1) % 365
    gd = days + 1
    leap = (gy % 4 == 0 and gy % 100 != 0) or gy % 400 == 0
    month_days = [0, 31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
    gm = 0
    while gm < 13 and gd > month_days[gm]:
        gd -= month_days[gm]
        gm += 1
    return gy, gm, gd


def to_jalali(d):
    """date -> (سال، ماه، روز) شمسی"""
    return gregorian_to_jalali(d.year, d.month, d.day)


def format_jalali(d):
    jy, jm, jd = to_jalali(d)
    return f"{jy:04d}/{jm:02d}/{jd:02d}"


def parse_jalali(text):
    """رشته‌ی شمسی مثل 1405/08/17 (با ارقام فارسی یا لاتین) -> date یا None"""
    if not text:
        return None
    text = str(text).strip().translate(_DIGITS).replace("-", "/")
    parts = text.split("/")
    if len(parts) != 3:
        return None
    try:
        jy, jm, jd = (int(p) for p in parts)
        if not (1 <= jm <= 12 and 1 <= jd <= 31):
            return None
        gy, gm, gd = jalali_to_gregorian(jy, jm, jd)
        result = datetime.date(gy, gm, gd)
    except (ValueError, OverflowError):
        return None
    # اگر روز نامعتبر بوده (مثلا ۳۱ مهر) رفت‌وبرگشت جواب متفاوتی می‌دهد
    if gregorian_to_jalali(gy, gm, gd) != (jy, jm, jd):
        return None
    return result
