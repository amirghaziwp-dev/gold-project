from django.urls import path

from . import views

app_name = "settlements"

urlpatterns = [
    path("", views.settlement_list, name="list"),
    path("<int:pk>/", views.settlement_detail, name="detail"),
    path("<int:pk>/proof/", views.upload_proof, name="upload_proof"),
    path("<int:pk>/confirm/", views.confirm, name="confirm"),
    path("<int:pk>/deny/", views.deny, name="deny"),
    path("<int:pk>/resolve/", views.resolve, name="resolve"),
    path("proof/<int:pk>/file/", views.proof_file, name="proof_file"),
]
