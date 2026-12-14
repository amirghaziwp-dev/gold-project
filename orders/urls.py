from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("", views.order_list, name="list"),
    path("place/", views.place, name="place"),
    path("cancel/<int:pk>/", views.cancel, name="cancel"),
    path("conditional/", views.conditional, name="conditional"),
    path("conditional/cancel/<int:pk>/", views.cancel_conditional, name="cancel_conditional"),
]
