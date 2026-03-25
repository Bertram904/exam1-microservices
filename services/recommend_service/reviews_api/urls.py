from django.urls import path

from .views import HealthView, RecommendationsView, ReviewsView

urlpatterns = [
    path("health/", HealthView.as_view()),
    path("reviews/", ReviewsView.as_view()),
    path("recommendations/", RecommendationsView.as_view()),
]

