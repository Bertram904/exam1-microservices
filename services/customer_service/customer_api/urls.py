from django.urls import path

from .views import (
    CartItemsView,
    HealthView,
    LaptopDetailView,
    LoginView,
    MobileDetailView,
    ProductSearchView,
    RegisterView,
)

urlpatterns = [
    path("health/", HealthView.as_view()),
    path("auth/register/", RegisterView.as_view()),
    path("auth/login/", LoginView.as_view()),
    path("products/search/", ProductSearchView.as_view()),
    path("products/laptop/<int:product_id>/", LaptopDetailView.as_view()),
    path("products/mobile/<int:product_id>/", MobileDetailView.as_view()),
    path("cart/items/", CartItemsView.as_view()),
]

