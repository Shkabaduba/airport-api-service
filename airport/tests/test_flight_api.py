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
    Order,
    Ticket,
)


FLIGHT_URL = reverse("airport:flight-list")


class UnauthenticatedFlightApiTests(APITestCase):
    def setUp(self):
        self.client = APIClient()

    def test_auth_required(self):
        response = self.client.get(FLIGHT_URL)
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)


class AuthenticatedFlightApiTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.user = get_user_model().objects.create_user(
            "user@test.com",
            "testpass123",
        )
        self.client.force_authenticate(self.user)

    def test_list_required(self):
        response = self.client.get(FLIGHT_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_create_flight_forbidden(self):
        response = self.client.post(FLIGHT_URL, {})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_tickets_available_calculation(self):
        source = Airport.objects.create(name="KBP", closest_big_city="Kyiv")
        destination = Airport.objects.create(
            name="BCN", closest_big_city="Barcelona"
        )
        route = Route.objects.create(
            source=source, destination=destination, distance=2400
        )
        airplane_type = AirplaneType.objects.create(name="Boeing")
        airplane = Airplane.objects.create(
            name="Boeing 737",
            rows=10,
            seats_in_row=6,
            airplane_type=airplane_type,
        )
        flight = Flight.objects.create(
            route=route,
            airplane=airplane,
            departure_time="2026-12-25T10:00:00Z",
            arrival_time="2026-12-25T14:00:00Z",
        )
        order = Order.objects.create(user=self.user)
        Ticket.objects.create(row=1, seat=1, flight=flight, order=order)
        Ticket.objects.create(row=1, seat=2, flight=flight, order=order)

        response = self.client.get(FLIGHT_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]["tickets_available"], 58)


class AdminFlightApiTests(APITestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = get_user_model().objects.create_user(
            "admin@test.com",
            "adminpass123",
            is_staff=True,
        )
        self.client.force_authenticate(self.admin)

    def test_create_flight(self):
        source = Airport.objects.create(name="KBP", closest_big_city="Kyiv")
        destination = Airport.objects.create(
            name="BCN", closest_big_city="Barcelona"
        )
        route = Route.objects.create(
            source=source, destination=destination, distance=2400
        )
        airplane_type = AirplaneType.objects.create(name="Boeing")
        airplane = Airplane.objects.create(
            name="Boeing 737",
            rows=20,
            seats_in_row=6,
            airplane_type=airplane_type,
        )
        payload = {
            "route": route.id,
            "airplane": airplane.id,
            "departure_time": "2026-12-25T10:00:00Z",
            "arrival_time": "2026-12-25T14:00:00Z",
        }
        response = self.client.post(FLIGHT_URL, payload)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_partial_update_flight(self):
        source = Airport.objects.create(name="KBP", closest_big_city="Kyiv")
        destination = Airport.objects.create(
            name="BCN", closest_big_city="Barcelona"
        )
        route = Route.objects.create(
            source=source, destination=destination, distance=2400
        )
        airplane_type = AirplaneType.objects.create(name="Boeing")
        airplane = Airplane.objects.create(
            name="Boeing 737",
            rows=20,
            seats_in_row=6,
            airplane_type=airplane_type,
        )
        flight = Flight.objects.create(
            route=route,
            airplane=airplane,
            departure_time="2026-12-25T10:00:00Z",
            arrival_time="2026-12-25T14:00:00Z",
        )
        url = reverse("airport:flight-detail", args=[flight.id])
        response = self.client.patch(
            url, {"arrival_time": "2026-12-25T16:00:00Z"}
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
