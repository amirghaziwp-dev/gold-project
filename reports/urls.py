from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.history, name="history"),
    path("csv/", views.export_csv, name="csv"),
]
