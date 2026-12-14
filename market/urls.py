from django.urls import path

from . import views

app_name = "market"

urlpatterns = [
    path("", views.table, name="table"),
    path("prices.json", views.prices_json, name="prices_json"),
    path("panel/", views.panel, name="panel"),
    path("panel/set-price/", views.set_price_view, name="set_price"),
    path("panel/toggle/", views.toggle_market, name="toggle"),
    path("panel/fetch-api/", views.fetch_api, name="fetch_api"),
]
