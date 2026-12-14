from decimal import Decimal

from django import forms

from market.models import Product

from .models import ConditionalOrder, Order


class OrderForm(forms.Form):
    product = forms.ModelChoiceField(queryset=Product.objects.filter(is_active=True), label="محصول")
    quantity = forms.DecimalField(label="مقدار", max_digits=14, decimal_places=3,
                                  min_value=Decimal("0.001"))

    def clean(self):
        cd = super().clean()
        product, qty = cd.get("product"), cd.get("quantity")
        if product and qty is not None:
            try:
                cd["quantity"] = product.validate_quantity(qty)
            except ValueError as exc:
                self.add_error("quantity", str(exc))
        return cd


class ConditionalForm(OrderForm):
    side = forms.ChoiceField(label="نوع سفارش", choices=Order.SIDE_CHOICES)
    operator = forms.ChoiceField(label="شرط اجرا", choices=ConditionalOrder.OPERATOR_CHOICES)
    target_price = forms.IntegerField(label="قیمت هدف (تومان)", min_value=1)
