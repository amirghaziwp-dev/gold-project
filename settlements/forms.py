import os

from django import forms
from django.conf import settings

ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".pdf"}


class ProofForm(forms.Form):
    tracking_code = forms.CharField(label="کد پیگیری", required=False, max_length=64)
    image = forms.FileField(label="تصویر رسید (jpg / png / pdf)", required=False)

    def clean_image(self):
        f = self.cleaned_data.get("image")
        if f:
            ext = os.path.splitext(f.name)[1].lower()
            if ext not in ALLOWED_EXTENSIONS:
                raise forms.ValidationError("فقط فایل jpg، png یا pdf مجاز است.")
            if f.size > settings.MAX_RECEIPT_MB * 1024 * 1024:
                raise forms.ValidationError(f"حجم فایل نباید بیشتر از {settings.MAX_RECEIPT_MB} مگابایت باشد.")
        return f

    def clean(self):
        cd = super().clean()
        if not cd.get("tracking_code") and not cd.get("image") and not self.errors:
            raise forms.ValidationError("کد پیگیری یا تصویر رسید را وارد کنید.")
        return cd
