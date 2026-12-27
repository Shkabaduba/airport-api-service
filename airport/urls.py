from django.urls import path, include
from rest_framework.routers import DefaultRouter

from airport.views import (
    AirportViewSet,
    RouteViewSet,
    CrewViewSet,
    FlightViewSet,
    OrderViewSet,
    AirplaneTypeViewSet,
    AirplaneViewSet,
)


app_name = "airport"
router = DefaultRouter()
router.register(r"airports", AirportViewSet)
router.register(r"routes", RouteViewSet)
router.register(r"crews", CrewViewSet)
router.register(r"airplane_types", AirplaneTypeViewSet)
router.register(r"airplanes", AirplaneViewSet)
router.register(r"flights", FlightViewSet)
router.register(r"orders", OrderViewSet)

urlpatterns = [path("", include(router.urls))]
