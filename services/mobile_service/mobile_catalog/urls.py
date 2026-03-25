from django.urls import path

from .views import HealthView, MobileBulkView, MobileDetailView, MobileSearchView

urlpatterns = [
    path("health/", HealthView.as_view()),
    path("search/", MobileSearchView.as_view()),
    path("bulk/", MobileBulkView.as_view()),
    path("<int:product_id>/", MobileDetailView.as_view()),
]

