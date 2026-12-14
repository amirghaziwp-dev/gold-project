from django.core.management.base import BaseCommand

from market.services import PriceError, update_prices_from_api


class Command(BaseCommand):
    help = "قیمت‌ها را از API بگیر و ثبت کن (می‌توانید با cron / زمان‌بند ویندوز تکرار کنید)"

    def handle(self, *args, **options):
        try:
            updated = update_prices_from_api()
        except PriceError as exc:
            self.stderr.write(str(exc))
            return
        self.stdout.write(f"به‌روزرسانی شد: {', '.join(updated) if updated else 'تغییری نبود'}")
