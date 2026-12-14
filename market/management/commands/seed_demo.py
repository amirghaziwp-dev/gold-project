from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from market.models import MarketState, Price, Product
from orders.models import Order

DEMO_PASSWORD = "demo12345"


class Command(BaseCommand):
    help = "داده‌ی نمونه می‌سازد: کاربران، محصولات، قیمت‌ها و موجودی تأمین‌کننده‌ها"

    def handle(self, *args, **options):
        User = get_user_model()

        def make(username, role, shop, **extra):
            user, created = User.objects.get_or_create(
                username=username, defaults={"role": role, "shop_name": shop, **extra})
            if created:
                user.set_password(DEMO_PASSWORD if role != "admin" else "admin12345")
                user.save()
            return user

        make("admin", "admin", "مدیر سیستم")
        make("dealer1", "dealer", "طلافروشی الف", phone="09120000001")
        make("dealer2", "dealer", "طلافروشی ب", phone="09120000002")
        make("supplier1", "supplier", "تأمین‌کننده‌ی یک", phone="09120000011")
        make("supplier2", "supplier", "تأمین‌کننده‌ی دو", phone="09120000012")

        items = [
            ("طلای آب‌شده", Product.GRAM, "melted", 3_500_000),
            ("سکه‌ی امامی", Product.PIECE, "emami", 42_000_000),
            ("نیم‌سکه", Product.PIECE, "nim", 22_000_000),
            ("ربع‌سکه", Product.PIECE, "rob", 12_000_000),
        ]
        for i, (name, unit, code, price) in enumerate(items):
            product, created = Product.objects.get_or_create(
                name=name, defaults={"unit": unit, "api_code": code, "sort_order": i})
            if created:
                Price.objects.create(product=product, price=price, source=Price.MANUAL)

        melted = Product.objects.get(api_code="melted")
        emami = Product.objects.get(api_code="emami")
        if not Order.objects.exists():
            for supplier, product, qty in [
                ("supplier1", melted, "500"), ("supplier2", melted, "300"),
                ("supplier1", emami, "40"),
            ]:
                Order.objects.create(
                    user=User.objects.get(username=supplier), product=product, side=Order.SELL,
                    quantity=Decimal(qty), remaining=Decimal(qty),
                    price=product.current_price(), source=Order.STOCK)

        state = MarketState.get()
        state.is_open = True
        state.save()

        self.stdout.write(self.style.SUCCESS("داده‌ی نمونه ساخته شد."))
        self.stdout.write("ادمین:        admin / admin12345")
        self.stdout.write(f"طلافروش‌ها:    dealer1 , dealer2 / {DEMO_PASSWORD}")
        self.stdout.write(f"تأمین‌کننده‌ها: supplier1 , supplier2 / {DEMO_PASSWORD}")
