import json
from urllib.request import Request, urlopen

from django.conf import settings
from django.db import transaction

from .models import Price, Product


class PriceError(Exception):
    pass


def set_price(product, price, changed_by=None, source=Price.MANUAL):
    """قیمت جدید را ثبت می‌کند و بعد سفارش‌های شرطی آن محصول را بررسی می‌کند."""
    try:
        price = int(price)
    except (TypeError, ValueError):
        raise PriceError("قیمت باید عدد باشد.")
    if price <= 0:
        raise PriceError("قیمت باید بزرگ‌تر از صفر باشد.")

    last = product.prices.first()
    if last and last.price == price and source == Price.API:
        return None  # تغییری نکرده؛ رکورد اضافه نمی‌سازیم

    with transaction.atomic():
        obj = Price.objects.create(product=product, price=price, source=source,
                                   changed_by=changed_by)

    from orders.services import run_conditionals

    run_conditionals(product)
    return obj


def fetch_prices():
    """JSON قیمت‌ها را از API می‌گیرد: {کد_محصول: قیمت}"""
    url = settings.PRICE_API_URL
    if not url:
        raise PriceError("آدرس API قیمت تنظیم نشده است (متغیر PRICE_API_URL).")
    try:
        req = Request(url, headers={"User-Agent": "gold-platform"})
        with urlopen(req, timeout=settings.PRICE_API_TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except Exception as exc:
        raise PriceError(f"خطا در دریافت قیمت از API: {exc}")
    if isinstance(data, dict) and isinstance(data.get("prices"), dict):
        data = data["prices"]
    if not isinstance(data, dict):
        raise PriceError("فرمت پاسخ API نامعتبر است.")
    return data


def update_prices_from_api(changed_by=None):
    """قیمت همه‌ی محصولاتی که کد API دارند به‌روز می‌شود. نام محصولات تغییرکرده را برمی‌گرداند."""
    data = fetch_prices()
    updated = []
    for product in Product.objects.filter(is_active=True).exclude(api_code=""):
        if product.api_code not in data:
            continue
        try:
            value = int(float(data[product.api_code]))
        except (TypeError, ValueError):
            continue
        if value > 0 and set_price(product, value, changed_by, Price.API):
            updated.append(product.name)
    return updated
