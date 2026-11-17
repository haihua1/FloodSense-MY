"""Verified supported-location configuration and privacy-safe distance helpers."""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt
from typing import Any, Mapping


# Coordinates are taken from the project's historical weather/training CSVs.
SUPPORTED_LOCATIONS = {
    "Kajang": {"latitude": 2.9935, "longitude": 101.7874},
    "Klang": {"latitude": 3.0430, "longitude": 101.4450},
    "Kuala Lumpur": {"latitude": 3.1390, "longitude": 101.6869},
    "Subang Jaya": {"latitude": 3.0438, "longitude": 101.5813},
}

# The prototype is trained on four Klang Valley locations, not nationwide data.
OUTSIDE_COVERAGE_WARNING_KM = 30.0
EARTH_RADIUS_KM = 6371.0088


class LocationValidationError(ValueError):
    """Raised when a location coordinate or supported-location map is invalid."""


def validate_coordinates(latitude: float, longitude: float) -> tuple[float, float]:
    """Return validated numeric coordinates without persisting them."""
    try:
        latitude_value = float(latitude)
        longitude_value = float(longitude)
    except (TypeError, ValueError) as exc:
        raise LocationValidationError("Coordinates must be numeric values.") from exc
    if not -90 <= latitude_value <= 90:
        raise LocationValidationError("Latitude must be between -90 and 90.")
    if not -180 <= longitude_value <= 180:
        raise LocationValidationError("Longitude must be between -180 and 180.")
    return latitude_value, longitude_value


def calculate_distance_km(
    latitude_1: float,
    longitude_1: float,
    latitude_2: float,
    longitude_2: float,
) -> float:
    """Calculate great-circle distance between two validated coordinates."""
    lat_1, lon_1 = validate_coordinates(latitude_1, longitude_1)
    lat_2, lon_2 = validate_coordinates(latitude_2, longitude_2)
    latitude_delta = radians(lat_2 - lat_1)
    longitude_delta = radians(lon_2 - lon_1)
    haversine_value = (
        sin(latitude_delta / 2) ** 2
        + cos(radians(lat_1)) * cos(radians(lat_2)) * sin(longitude_delta / 2) ** 2
    )
    return EARTH_RADIUS_KM * 2 * asin(sqrt(haversine_value))


def find_nearest_supported_location(
    user_latitude: float,
    user_longitude: float,
    supported_locations: Mapping[str, Mapping[str, Any]] = SUPPORTED_LOCATIONS,
) -> dict[str, Any]:
    """Find the nearest configured dataset location without storing user coordinates."""
    latitude, longitude = validate_coordinates(user_latitude, user_longitude)
    if not supported_locations:
        raise LocationValidationError("No supported locations are configured.")

    nearest_name: str | None = None
    nearest_distance: float | None = None
    for location_name, coordinates in supported_locations.items():
        if not isinstance(coordinates, Mapping):
            raise LocationValidationError(f"Coordinates for {location_name!r} are invalid.")
        try:
            distance = calculate_distance_km(
                latitude,
                longitude,
                coordinates["latitude"],
                coordinates["longitude"],
            )
        except KeyError as exc:
            raise LocationValidationError(f"Coordinates for {location_name!r} are incomplete.") from exc
        if nearest_distance is None or distance < nearest_distance:
            nearest_name = str(location_name)
            nearest_distance = distance

    assert nearest_name is not None and nearest_distance is not None
    return {
        "location_name": nearest_name,
        "distance_km": round(nearest_distance, 2),
        "display_latitude": round(latitude, 3),
        "display_longitude": round(longitude, 3),
        "outside_coverage_area": nearest_distance > OUTSIDE_COVERAGE_WARNING_KM,
    }
