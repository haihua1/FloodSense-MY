from __future__ import annotations

import unittest
from unittest.mock import Mock
import time
from urllib.error import URLError

from services.govmy_client import (
    WEATHER_FORECAST_URL,
    CacheEntry,
    GovMyClient,
    classify_hourly_rainfall,
)


class GovMyClientRefreshTests(unittest.TestCase):
    def test_force_refresh_fetches_new_payload_before_cache_ttl_expires(self):
        client = GovMyClient(min_fetch_interval=60)
        cached_payload = [{"source": "cached"}]
        refreshed_payload = [{"source": "upstream"}]
        cache = CacheEntry(payload=cached_payload, fetched_at=1.0, ttl_seconds=600.0)
        fetched = Mock(return_value=refreshed_payload)
        client._fetch_json = fetched
        saved_cache = []

        payload, status, error = client._load_with_cache(
            url="https://example.test/feed",
            cache=cache,
            ttl=600.0,
            last_fetch=time.monotonic(),
            set_cache=saved_cache.append,
            set_last_fetch=lambda _value: None,
            force_refresh=True,
        )

        self.assertEqual(payload, refreshed_payload)
        self.assertEqual(status, "fresh")
        self.assertIsNone(error)
        fetched.assert_called_once_with("https://example.test/feed")
        self.assertEqual(len(saved_cache), 1)

    def test_bundled_fallback_is_used_when_first_upstream_request_fails(self):
        client = GovMyClient()
        client._fetch_json = Mock(side_effect=URLError("offline"))
        client._load_fallback = Mock(return_value=[{"source": "bundled"}])

        payload, status, error = client._load_with_cache(
            url=WEATHER_FORECAST_URL,
            cache=None,
            ttl=600.0,
            last_fetch=0.0,
            set_cache=lambda _entry: None,
            set_last_fetch=lambda _value: None,
            force_refresh=True,
        )

        self.assertEqual(payload, [{"source": "bundled"}])
        self.assertEqual(status, "bundled_fallback")
        self.assertIn("offline", error)

    def test_station_thresholds_are_preserved_without_derivation(self):
        client = GovMyClient()
        station = client._normalize_station(
            {
                "station_name": "Test Station",
                "water_level_indicator": "WARNING",
                "water_level_normal_level": "10.0",
                "water_level_alert_level": "11.0",
                "water_level_warning_level": "12.0",
                "water_level_danger_level": "13.0",
            }
        )

        self.assertEqual(
            [station[f"water_level_{level}_level"] for level in ("normal", "alert", "warning", "danger")],
            [10.0, 11.0, 12.0, 13.0],
        )

    def test_official_hourly_rainfall_bands(self):
        self.assertEqual(
            [classify_hourly_rainfall(value) for value in (0, 1, 10, 11, 30, 31, 60, 61)],
            ["No rainfall", "Light", "Light", "Moderate", "Moderate", "Heavy", "Heavy", "Very Heavy"],
        )
        self.assertIsNone(classify_hourly_rainfall(0.5))


if __name__ == "__main__":
    unittest.main()
