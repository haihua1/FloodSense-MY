from __future__ import annotations

import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from main import app
from services.location_support import (
    OUTSIDE_COVERAGE_WARNING_KM,
    SUPPORTED_LOCATIONS,
    LocationValidationError,
    calculate_distance_km,
    find_nearest_supported_location,
)


class LocationSupportTests(unittest.TestCase):
    def test_distance_calculation_returns_zero_for_same_coordinates(self) -> None:
        kajang = SUPPORTED_LOCATIONS["Kajang"]
        self.assertAlmostEqual(
            calculate_distance_km(kajang["latitude"], kajang["longitude"], kajang["latitude"], kajang["longitude"]),
            0.0,
            places=6,
        )

    def test_nearest_supported_location_is_selected(self) -> None:
        kajang = SUPPORTED_LOCATIONS["Kajang"]
        result = find_nearest_supported_location(kajang["latitude"], kajang["longitude"])
        self.assertEqual(result["location_name"], "Kajang")
        self.assertEqual(result["distance_km"], 0.0)

    def test_invalid_latitude_is_rejected(self) -> None:
        with self.assertRaises(LocationValidationError):
            find_nearest_supported_location(91, 101.7)

    def test_invalid_longitude_is_rejected(self) -> None:
        with self.assertRaises(LocationValidationError):
            find_nearest_supported_location(3.1, 181)

    def test_empty_supported_locations_are_rejected(self) -> None:
        with self.assertRaises(LocationValidationError):
            find_nearest_supported_location(3.1, 101.7, {})

    def test_automatic_location_override_can_be_confirmed(self) -> None:
        subang_jaya = SUPPORTED_LOCATIONS["Subang Jaya"]
        result = find_nearest_supported_location(subang_jaya["latitude"], subang_jaya["longitude"])
        self.assertEqual(result["location_name"], "Subang Jaya")

    def test_outside_coverage_warning_is_flagged(self) -> None:
        result = find_nearest_supported_location(5.4164, 100.3327)
        self.assertTrue(result["outside_coverage_area"])
        self.assertGreater(result["distance_km"], OUTSIDE_COVERAGE_WARNING_KM)

    def test_coordinates_are_not_returned_at_exact_precision(self) -> None:
        result = find_nearest_supported_location(3.1234567, 101.7654321)
        self.assertEqual(result["display_latitude"], 3.123)
        self.assertEqual(result["display_longitude"], 101.765)
        self.assertNotIn("user_latitude", result)
        self.assertNotIn("user_longitude", result)


class PredictionAccessibilityTests(unittest.TestCase):
    def test_prediction_page_contains_optional_detection_controls(self) -> None:
        with TestClient(app) as client:
            response = client.get("/predict")
        self.assertEqual(response.status_code, 200)
        self.assertIn("Detect My Location", response.text)
        self.assertIn("Location access is optional", response.text)
        self.assertIn("beginner_location_name", response.text)

    def test_prediction_remains_available_without_location_permission(self) -> None:
        payload = {
            "location_name": "Kajang",
            "precipitation": 10,
            "temperature_2m": 27,
            "relative_humidity_2m": 88,
            "wind_speed_10m": 10,
            "pressure_msl": 1008,
            "cloud_cover": 92,
            "rain_3h": 12,
            "rain_6h": 20,
            "rain_24h": 45,
        }
        with TestClient(app) as client:
            response = client.post("/api/predict", json=payload)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["location"], "Kajang")

    def test_browser_detection_failure_paths_are_present(self) -> None:
        script_path = Path(__file__).resolve().parents[1] / "static" / "js" / "predict.js"
        with script_path.open(encoding="utf-8") as file:
            source = file.read()
        self.assertIn("navigator.geolocation", source)
        self.assertIn("showLocationDetectionFallback", source)
        self.assertIn("Location access was not provided. Please select a supported location manually.", source)


if __name__ == "__main__":
    unittest.main()
