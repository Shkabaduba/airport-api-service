from django.contrib.auth import get_user_model
from rest_framework.reverse import reverse
from rest_framework.test import APITestCase, APIClient
from rest_framework import status

from airport.models import (
    Airport,
    Route,
    AirplaneType,
    Airplane,
    Flight,
)


ORDER_URL = reverse("airport:order-list")


class OrderApiTest(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "user@test.com",
            "testpass123"
        )
        self.client.force_authenticate(self.user)

        source = Airport.objects.create(name="KBP", closest_big_city="Kyiv")
        destination = Airport.objects.create(
            name="BCN", closest_big_city="Barcelona"
        )
        airplane_type = AirplaneType.objects.create(name="Boeing")
        airplane = Airplane.objects.create(
            name="Boeing 737",
            rows=10,
            seats_in_row=6,
            airplane_type=airplane_type,
        )
        route = Route.objects.create(
            source=source, destination=destination, distance=2400
        )
        self.flight = Flight.objects.create(
            route=route,
            airplane=airplane,
            departure_time="2026-12-25T10:00:00Z",
            arrival_time="2026-12-25T14:00:00Z",
        )

    def test_create_order_with_valid_ticket(self):
        payload = {
            "tickets": [
                {"row": 1, "seat": 1, "flight": self.flight.id},
            ]
        }
        response = self.client.post(ORDER_URL, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_order_invalid_ticket(self):
        payload = {
            "tickets": [
                {"row": 99, "seat": 1, "flight": self.flight.id},
            ]
        }
        response = self.client.post(ORDER_URL, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_duplicate_seat_in_same_order(self):
        payload = {
            "tickets": [
                {"row": 1, "seat": 1, "flight": self.flight.id},
                {"row": 1, "seat": 1, "flight": self.flight.id},
            ]
        }
        response = self.client.post(ORDER_URL, payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_already_taken_seat(self):
        payload = {
            "tickets": [
                {"row": 2, "seat": 3, "flight": self.flight.id},
            ]
        }
        first = self.client.post(ORDER_URL, payload, format="json")
        self.assertEqual(first.status_code, status.HTTP_201_CREATED)

        second_ = self.client.post(ORDER_URL, payload, format="json")
        self.assertEqual(second_.status_code, status.HTTP_400_BAD_REQUEST)
