from datetime import timedelta
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import User
from market.models import MarketState, Price, Product
from market.services import set_price
from orders.models import ConditionalOrder, Order
from orders.services import OrderError, place_buy, place_sell
from settlements.models import Settlement


class BaseCase(TestCase):
    def setUp(self):
        self.dealer = User.objects.create_user("d1", password="x", role="dealer", shop_name="الف")
        self.dealer2 = User.objects.create_user("d2", password="x", role="dealer", shop_name="ب")
        self.s1 = User.objects.create_user("s1", password="x", role="supplier", shop_name="تأمین ۱")
        self.s2 = User.objects.create_user("s2", password="x", role="supplier", shop_name="تأمین ۲")
        self.admin = User.objects.create_superuser("root", password="x")
        self.product = Product.objects.create(name="آب‌شده", unit=Product.GRAM)
        Price.objects.create(product=self.product, price=1000)
        state = MarketState.get()
        state.is_open = True
        state.save()


class TradingTests(BaseCase):
    def test_fifo_and_separate_settlement_per_seller(self):
        place_sell(self.s1, self.product, "5")
        place_sell(self.s2, self.product, "5")
        _, trades = place_buy(self.dealer, self.product, "7")
        self.assertEqual(len(trades), 2)
        self.assertEqual(Settlement.objects.filter(buyer=self.dealer).count(), 2)
        s1_settlement = Settlement.objects.get(buyer=self.dealer, seller=self.s1)
        s2_settlement = Settlement.objects.get(buyer=self.dealer, seller=self.s2)
        self.assertEqual(s1_settlement.amount, 5000)
        self.assertEqual(s2_settlement.amount, 2000)
        remaining = Order.objects.get(user=self.s2, side=Order.SELL).remaining
        self.assertEqual(remaining, Decimal("3"))

    def test_same_seller_same_day_is_aggregated(self):
        place_sell(self.s1, self.product, "10")
        place_buy(self.dealer, self.product, "2")
        place_buy(self.dealer, self.product, "3")
        self.assertEqual(Settlement.objects.count(), 1)
        self.assertEqual(Settlement.objects.get().amount, 5000)

    def test_insufficient_stock_is_rejected(self):
        place_sell(self.s1, self.product, "1")
        with self.assertRaises(OrderError):
            place_buy(self.dealer, self.product, "2")
        self.assertFalse(Order.objects.filter(side=Order.BUY).exists())

    def test_market_closed(self):
        state = MarketState.get()
        state.is_open = False
        state.save()
        place_sell(self.s1, self.product, "5")  # تأمین‌کننده می‌تواند موجودی بگذارد
        with self.assertRaises(OrderError):
            place_buy(self.dealer, self.product, "1")

    def test_cannot_buy_own_offer(self):
        place_sell(self.dealer, self.product, "5")
        with self.assertRaises(OrderError):
            place_buy(self.dealer, self.product, "1")

    def test_overdue_debt_blocks_orders(self):
        Settlement.objects.create(
            buyer=self.dealer, seller=self.s1, trade_date=timezone.localdate(),
            amount=1, due_at=timezone.now() - timedelta(hours=1))
        with self.assertRaises(OrderError):
            place_buy(self.dealer, self.product, "1")

    def test_piece_quantity_must_be_integer(self):
        coin = Product.objects.create(name="سکه", unit=Product.PIECE)
        Price.objects.create(product=coin, price=5000)
        with self.assertRaises(OrderError):
            place_sell(self.s1, coin, "1.5")

    def test_conditional_buy_executes_on_price_drop(self):
        place_sell(self.s1, self.product, "5")
        cond = ConditionalOrder.objects.create(
            user=self.dealer, product=self.product, side=Order.BUY,
            operator=ConditionalOrder.LTE, target_price=900, quantity=Decimal("2"))
        set_price(self.product, 950, changed_by=self.admin)
        cond.refresh_from_db()
        self.assertEqual(cond.status, ConditionalOrder.ACTIVE)
        set_price(self.product, 800, changed_by=self.admin)
        cond.refresh_from_db()
        self.assertEqual(cond.status, ConditionalOrder.EXECUTED)
        self.assertEqual(Settlement.objects.get().amount, 1600)


class SettlementFlowTests(BaseCase):
    def test_pay_confirm_flow_and_permissions(self):
        place_sell(self.s1, self.product, "5")
        place_buy(self.dealer, self.product, "2")
        settlement = Settlement.objects.get()
        url = reverse("settlements:upload_proof", args=[settlement.pk])

        self.client.login(username="d1", password="x")
        resp = self.client.post(url, {"tracking_code": "123456"})
        self.assertEqual(resp.status_code, 302)
        settlement.refresh_from_db()
        self.assertEqual(settlement.status, Settlement.PAID)

        # طلافروش دیگر نباید تسویه‌ی دیگران را ببیند
        self.client.login(username="d2", password="x")
        resp = self.client.get(reverse("settlements:detail", args=[settlement.pk]))
        self.assertEqual(resp.status_code, 403)

        # فروشنده تأیید می‌کند
        self.client.login(username="s1", password="x")
        self.client.post(reverse("settlements:confirm", args=[settlement.pk]))
        settlement.refresh_from_db()
        self.assertEqual(settlement.status, Settlement.SETTLED)

    def test_pages_load(self):
        place_sell(self.s1, self.product, "5")
        place_buy(self.dealer, self.product, "1")
        self.client.login(username="d1", password="x")
        for name in ["market:table", "orders:list", "orders:conditional", "settlements:list",
                     "reports:history", "notifications:list", "market:prices_json"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
        self.client.login(username="root", password="x")
        for name in ["market:panel", "settlements:list", "reports:history"]:
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)
