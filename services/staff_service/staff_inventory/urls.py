from django.urls import path

from .views import HealthView, InventoryGetView, InventorySetView, InventoryUpdateView

urlpatterns = [
    path("health/", HealthView.as_view()),
    path("inventory/update/", InventoryUpdateView.as_view()),
    path("inventory/", InventoryGetView.as_view()),
    path("inventory/set/", InventorySetView.as_view()),
]

