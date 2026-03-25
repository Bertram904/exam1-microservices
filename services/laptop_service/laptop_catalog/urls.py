from django.urls import path

from .views import HealthView, LaptopBulkView, LaptopDetailView, LaptopSearchView

urlpatterns = [
    path("health/", HealthView.as_view()),
    path("search/", LaptopSearchView.as_view()),
    path("bulk/", LaptopBulkView.as_view()),
    path("<int:product_id>/", LaptopDetailView.as_view()),
]

