from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", RedirectView.as_view(pattern_name="market:table", permanent=False)),
    path("accounts/", include("accounts.urls")),
    path("market/", include("market.urls")),
    path("orders/", include("orders.urls")),
    path("settlements/", include("settlements.urls")),
    path("reports/", include("reports.urls")),
    path("notifications/", include("notifications.urls")),
]

admin.site.site_header = "مدیریت پلتفرم معاملات طلا"
admin.site.site_title = "مدیریت طلا"
admin.site.index_title = "مدیریت داده‌ها"
