from rest_framework import serializers
from rest_framework.relations import SlugRelatedField
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction, IntegrityError

from airport.models import (
    Airport,
    Crew,
    AirplaneType,
    Route, Airplane, Flight, Ticket, Order,
)


class AirportSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airport
        fields = ("id", "name", "closest_big_city")


class CrewSerializer(serializers.ModelSerializer):
    class Meta:
        model = Crew
        fields = ("id", "first_name", "last_name", "full_name")


class AirplaneTypeSerializer(serializers.ModelSerializer):
    class Meta:
        model = AirplaneType
        fields = ("id", "name")


class RouteSerializer(serializers.ModelSerializer):
    class Meta:
        model = Route
        fields = ("id", "source", "destination", "distance")

    def validate(self, data):
        source = data.get(
            "source",
            getattr(self.instance, "source", None),
        )
        destination = data.get(
            "destination",
            getattr(self.instance, "destination", None),
        )
        if source and destination and source == destination:
            raise serializers.ValidationError(
                "Source and destination cannot be the same."
            )
        return data


class RouteListSerializer(RouteSerializer):
    source = serializers.SlugRelatedField(
        many=False,
        read_only=True,
        slug_field="name",
    )
    destination = serializers.SlugRelatedField(
        many=False,
        read_only=True,
        slug_field="name",
    )

    class Meta:
        model = Route
        fields = ("id", "source", "destination", "distance")


class RouteDetailSerializer(RouteSerializer):
    source = AirportSerializer(many=False, read_only=True)
    destination = AirportSerializer(many=False, read_only=True)

    class Meta:
        model = Route
        fields = ("id", "source", "destination", "distance")


class AirplaneSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airplane
        fields = (
            "id",
            "name",
            "rows",
            "seats_in_row",
            "airplane_type",
            "capacity",
            "image"
        )
        read_only_fields = ("id", "image")


class AirplaneListSerializer(AirplaneSerializer):
    airplane_type = SlugRelatedField(
        many=False,
        read_only=True,
        slug_field="name",
    )


class AirplaneDetailSerializer(AirplaneSerializer):
    airplane_type = AirplaneTypeSerializer(many=False, read_only=True)


class AirplaneImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Airplane
        fields = ("id", "image")


class FlightSerializer(serializers.ModelSerializer):
    class Meta:
        model = Flight
        fields = (
            "id",
            "route",
            "airplane",
            "departure_time",
            "arrival_time",
            "crew"
        )

    def validate(self, data):
        departure_time = data.get(
            "departure_time",
            getattr(self.instance, "departure_time", None),
        )
        arrival_time = data.get(
            "arrival_time",
            getattr(self.instance, "arrival_time", None),
        )
        if departure_time and arrival_time and arrival_time <= departure_time:
            raise serializers.ValidationError(
                "Arrival time must be greater than departure time."
            )
        return data


class FlightListSerializer(FlightSerializer):
    route = serializers.StringRelatedField(read_only=True)
    airplane_name = serializers.CharField(
        source="airplane.name",
        read_only=True
    )
    airplane_capacity = serializers.IntegerField(
        source="airplane.capacity",
        read_only=True
    )
    tickets_available = serializers.IntegerField(
        read_only=True,
    )
    crew = serializers.SlugRelatedField(
        many=True,
        read_only=True,
        slug_field="full_name"
    )

    class Meta:
        model = Flight
        fields = (
            "id",
            "route",
            "airplane_name",
            "airplane_capacity",
            "tickets_available",
            "departure_time",
            "arrival_time",
            "crew",
        )


class FlightOrderSerializer(FlightListSerializer):
    class Meta:
        model = Flight
        fields = (
            "id",
            "route",
            "airplane_name",
            "airplane_capacity",
            "departure_time",
            "arrival_time",
            "crew",
        )


class TicketSeatsSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ("row", "seat")


class FlightDetailSerializer(FlightSerializer):
    route = RouteDetailSerializer(many=False, read_only=True)
    airplane = AirplaneDetailSerializer(many=False, read_only=True)
    crew = CrewSerializer(many=True, read_only=True)
    taken_places = TicketSeatsSerializer(
        source="tickets",
        many=True,
        read_only=True
    )

    class Meta:
        model = Flight
        fields = (
            "id",
            "route",
            "airplane",
            "departure_time",
            "arrival_time",
            "crew",
            "taken_places"
        )


class TicketSerializer(serializers.ModelSerializer):
    class Meta:
        model = Ticket
        fields = ("id", "row", "seat", "flight")

    def validate(self, data):
        data = super().validate(data)
        Ticket.validate_ticket(
            data["row"],
            data["seat"],
            data["flight"].airplane,
            serializers.ValidationError
        )
        return data


class TicketListSerializer(TicketSerializer):
    flight = FlightOrderSerializer(many=False, read_only=True)


class OrderSerializer(serializers.ModelSerializer):
    tickets = TicketSerializer(many=True, read_only=False, allow_empty=False)

    class Meta:
        model = Order
        fields = ("id", "tickets", "created_at")

    def create(self, validated_data):
        try:
            with transaction.atomic():
                tickets_data = validated_data.pop("tickets")
                order = Order.objects.create(**validated_data)
                for ticket in tickets_data:
                    Ticket.objects.create(order=order, **ticket)
        except (IntegrityError, DjangoValidationError):
            raise serializers.ValidationError(
                {"tickets": "One or more seats are already taken."}
            )
        return order

    def validate(self, data):
        tickets = data.get("tickets", [])
        seen = set()
        for ticket in tickets:
            seat_key = (ticket["flight"].id, ticket["row"], ticket["seat"])
            if seat_key in seen:
                raise serializers.ValidationError(
                    {"tickets": "Duplicate seat in the same order."}
                )
            seen.add(seat_key)
        return data


class OrderListSerializer(OrderSerializer):
    tickets = TicketListSerializer(many=True, read_only=True)
