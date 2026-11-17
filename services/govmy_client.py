"""Resilient client for data.gov.my official weather and flood feeds."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

WEATHER_FORECAST_URL = "https://api.data.gov.my/weather/forecast/"
FLOOD_WARNING_URL = "https://api.data.gov.my/flood-warning/"

KLANG_VALLEY_WEATHER_KEYS = {
    "Kajang": "Kajang",
    "Klang": "Klang",
    "Kuala Lumpur": "Kuala Lumpur",
    "Subang Jaya": "Subang Jaya",
}

KLANG_VALLEY_DISTRICTS = {
    "Klang",
    "Petaling",
    "Hulu Langat",
    "Gombak",
    "Kuala Langat",
    "Sepang",
    "Kuala Lumpur",
    "WP Kuala Lumpur",
    "Shah Alam",
    "Petaling Jaya",
    "Subang Jaya",
    "Kajang",
}

SEVERITY_ORDER = {"DANGER": 4, "WARNING": 3, "ALERT": 2, "NORMAL": 1, "ERROR": 0}
RAIN_SEVERITY = {"HEAVY": 3, "MODERATE": 2, "LIGHT": 1, "NO_RAINFALL": 0}


def classify_hourly_rainfall(value: float | None) -> str | None:
    """Apply Public Infobanjir's published one-hour rainfall bands."""
    if value == 0:
        return "No rainfall"
    if value is None or value < 1:
        return None
    if value <= 10:
        return "Light"
    if value <= 30:
        return "Moderate"
    if value <= 60:
        return "Heavy"
    return "Very Heavy"


@dataclass
class CacheEntry:
    payload: Any
    fetched_at: float
    ttl_seconds: float


@dataclass
class GovMyClient:
    weather_ttl: float = 600.0
    flood_ttl: float = 300.0
    min_fetch_interval: float = 30.0
    request_timeout: float = 20.0
    fallback_dir: Path | None = field(
        default_factory=lambda: Path(__file__).resolve().parent.parent / "data" / "public"
    )
    _weather_cache: CacheEntry | None = field(default=None, init=False, repr=False)
    _flood_cache: CacheEntry | None = field(default=None, init=False, repr=False)
    _last_weather_fetch: float = field(default=0.0, init=False, repr=False)
    _last_flood_fetch: float = field(default=0.0, init=False, repr=False)

    def _iso_now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _fetch_json(self, url: str) -> list[dict[str, Any]]:
        request = Request(url, headers={"Accept": "application/json", "User-Agent": "FloodSenseMY/1.0"})
        with urlopen(request, timeout=self.request_timeout) as response:
            raw = response.read().decode("utf-8")
        parsed = json.loads(raw)
        if parsed is None:
            return []
        if isinstance(parsed, dict):
            for key in ("data", "results", "items"):
                if isinstance(parsed.get(key), list):
                    return parsed[key]
            return [parsed]
        if isinstance(parsed, list):
            return [row for row in parsed if isinstance(row, dict)]
        raise ValueError(f"Unexpected payload type from {url}: {type(parsed).__name__}")

    def _fallback_path(self, url: str) -> Path | None:
        if self.fallback_dir is None:
            return None
        names = {
            WEATHER_FORECAST_URL: "weather_forecast_fallback.json",
            FLOOD_WARNING_URL: "flood_warning_fallback.json",
        }
        filename = names.get(url)
        return self.fallback_dir / filename if filename else None

    def _load_fallback(self, url: str) -> list[dict[str, Any]]:
        path = self._fallback_path(url)
        if path is None or not path.exists():
            return []
        parsed = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(parsed, list):
            return [row for row in parsed if isinstance(row, dict)]
        return []

    def _save_fallback(self, url: str, payload: list[dict[str, Any]]) -> None:
        path = self._fallback_path(url)
        if path is None:
            return
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            temporary.replace(path)
        except OSError:
            pass

    def _should_refresh(self, cache: CacheEntry | None, ttl: float, last_fetch: float) -> bool:
        if cache is None:
            return True
        if time.monotonic() - cache.fetched_at >= ttl:
            return True
        return False

    def _rate_limited(self, last_fetch: float) -> bool:
        return time.monotonic() - last_fetch < self.min_fetch_interval

    def _load_with_cache(
        self,
        *,
        url: str,
        cache: CacheEntry | None,
        ttl: float,
        last_fetch: float,
        set_cache,
        set_last_fetch,
        force_refresh: bool = False,
    ) -> tuple[list[dict[str, Any]], str, str | None]:
        refresh = force_refresh or self._should_refresh(cache, ttl, last_fetch)
        if refresh and not force_refresh and self._rate_limited(last_fetch) and cache is not None:
            return cache.payload, "stale", None

        if refresh:
            try:
                payload = self._fetch_json(url)
                if not payload:
                    if cache is not None:
                        return cache.payload, "stale_empty_upstream", "Upstream returned an empty list."
                    fallback = self._load_fallback(url)
                    if fallback:
                        return fallback, "bundled_fallback", "Upstream returned an empty list."
                    return [], "empty", "Upstream returned an empty list."
                entry = CacheEntry(payload=payload, fetched_at=time.monotonic(), ttl_seconds=ttl)
                set_cache(entry)
                set_last_fetch(time.monotonic())
                self._save_fallback(url, payload)
                return payload, "fresh", None
            except (HTTPError, URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
                if cache is not None:
                    return cache.payload, "stale_error", str(exc)
                fallback = self._load_fallback(url)
                if fallback:
                    return fallback, "bundled_fallback", str(exc)
                return [], "error", str(exc)

        assert cache is not None
        return cache.payload, "fresh_cached", None

    def _as_float(self, value: Any) -> float | None:
        if value is None:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _as_str(self, value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    def _location_name(self, row: dict[str, Any]) -> str | None:
        location = row.get("location")
        if isinstance(location, dict):
            return self._as_str(location.get("location_name"))
        return self._as_str(row.get("location_name"))

    def _forecast_risk(self, summary: str | None) -> str:
        text = (summary or "").lower()
        if not text or "tiada hujan" in text:
            return "low"
        if "kebanyakan" in text or "menyeluruh" in text or "ribut petir" in text:
            return "high"
        if "hujan" in text or "ribut" in text:
            return "moderate"
        return "low"

    def _normalize_forecast_day(self, row: dict[str, Any]) -> dict[str, Any] | None:
        date_value = self._as_str(row.get("date"))
        if date_value is None:
            return None
        summary = self._as_str(row.get("summary_forecast"))
        return {
            "date": date_value,
            "summary_forecast": summary,
            "summary_when": self._as_str(row.get("summary_when")),
            "morning_forecast": self._as_str(row.get("morning_forecast")),
            "afternoon_forecast": self._as_str(row.get("afternoon_forecast")),
            "night_forecast": self._as_str(row.get("night_forecast")),
            "min_temp": self._as_float(row.get("min_temp")),
            "max_temp": self._as_float(row.get("max_temp")),
            "risk_level": self._forecast_risk(summary),
        }

    def get_weather_forecast(self, *, force_refresh: bool = False) -> dict[str, Any]:
        raw_rows, cache_status, error = self._load_with_cache(
            url=WEATHER_FORECAST_URL,
            cache=self._weather_cache,
            ttl=self.weather_ttl,
            last_fetch=self._last_weather_fetch,
            set_cache=lambda entry: setattr(self, "_weather_cache", entry),
            set_last_fetch=lambda value: setattr(self, "_last_weather_fetch", value),
            force_refresh=force_refresh,
        )

        grouped: dict[str, list[dict[str, Any]]] = {}
        parse_errors = 0
        for row in raw_rows:
            location_name = self._location_name(row)
            if location_name is None:
                parse_errors += 1
                continue
            day = self._normalize_forecast_day(row)
            if day is None:
                parse_errors += 1
                continue
            grouped.setdefault(location_name, []).append(day)

        locations = []
        for display_name, upstream_name in KLANG_VALLEY_WEATHER_KEYS.items():
            days = sorted(grouped.get(upstream_name, []), key=lambda item: item["date"])
            locations.append(
                {
                    "location_name": display_name,
                    "upstream_name": upstream_name,
                    "days": days[:7],
                    "available": bool(days),
                }
            )

        return {
            "source_url": WEATHER_FORECAST_URL,
            "provider": "MET Malaysia via data.gov.my",
            "cache_status": cache_status,
            "fetched_at": self._iso_now(),
            "parse_errors": parse_errors,
            "error": error,
            "locations": locations,
        }

    def _normalize_station(self, row: dict[str, Any]) -> dict[str, Any] | None:
        station_name = self._as_str(row.get("station_name"))
        if station_name is None:
            return None
        indicator = self._as_str(row.get("water_level_indicator")) or "UNKNOWN"
        hourly_rainfall = self._as_float(row.get("rainfall_latest_1hr"))
        return {
            "station_id": self._as_str(row.get("station_id")),
            "station_name": station_name,
            "district": self._as_str(row.get("district")),
            "state": self._as_str(row.get("state")),
            "latitude": self._as_float(row.get("latitude")),
            "longitude": self._as_float(row.get("longitude")),
            "water_level_current": self._as_float(row.get("water_level_current")),
            "water_level_indicator": indicator,
            "water_level_normal_level": self._as_float(row.get("water_level_normal_level")),
            "water_level_alert_level": self._as_float(row.get("water_level_alert_level")),
            "water_level_warning_level": self._as_float(row.get("water_level_warning_level")),
            "water_level_danger_level": self._as_float(row.get("water_level_danger_level")),
            "water_level_trend": self._as_str(row.get("water_level_trend")),
            "water_level_update_datetime": self._as_str(row.get("water_level_update_datetime")),
            "rainfall_latest_1hr": hourly_rainfall,
            "rainfall_category": classify_hourly_rainfall(hourly_rainfall),
            "rainfall_total_today": self._as_float(row.get("rainfall_total_today")),
            "rainfall_indicator": self._as_str(row.get("rainfall_indicator")),
            "station_status": self._as_str(row.get("station_status")),
        }

    def _station_severity_score(self, station: dict[str, Any]) -> int:
        indicator = station.get("water_level_indicator")
        base = SEVERITY_ORDER.get(str(indicator), 0)
        rain = station.get("rainfall_indicator")
        rain_bonus = RAIN_SEVERITY.get(str(rain), 0)
        trend_bonus = 1 if station.get("water_level_trend") == "RISING" else 0
        return base * 10 + rain_bonus + trend_bonus

    def get_flood_warnings(self, *, limit: int = 40, force_refresh: bool = False) -> dict[str, Any]:
        raw_rows, cache_status, error = self._load_with_cache(
            url=FLOOD_WARNING_URL,
            cache=self._flood_cache,
            ttl=self.flood_ttl,
            last_fetch=self._last_flood_fetch,
            set_cache=lambda entry: setattr(self, "_flood_cache", entry),
            set_last_fetch=lambda value: setattr(self, "_last_flood_fetch", value),
            force_refresh=force_refresh,
        )

        stations: list[dict[str, Any]] = []
        parse_errors = 0
        for row in raw_rows:
            station = self._normalize_station(row)
            if station is None:
                parse_errors += 1
                continue
            district = station.get("district") or ""
            state = (station.get("state") or "").upper()
            in_klang_valley = district in KLANG_VALLEY_DISTRICTS or state in {"SELANGOR", "WILAYAH PERSEKUTUAN", "WP KUALA LUMPUR"}
            if in_klang_valley:
                stations.append(station)

        stations.sort(key=self._station_severity_score, reverse=True)
        alert_count = sum(1 for s in stations if s.get("water_level_indicator") in {"ALERT", "WARNING", "DANGER"})
        highest = "NORMAL"
        for level in ("DANGER", "WARNING", "ALERT"):
            if any(s.get("water_level_indicator") == level for s in stations):
                highest = level
                break

        return {
            "source_url": FLOOD_WARNING_URL,
            "provider": "JPS via data.gov.my",
            "cache_status": cache_status,
            "fetched_at": self._iso_now(),
            "parse_errors": parse_errors,
            "error": error,
            "summary": {
                "total_klang_valley_stations": len(stations),
                "active_warnings": alert_count,
                "highest_severity": highest,
            },
            "stations": stations[:limit],
        }

    def get_dashboard_payload(self, *, force_refresh: bool = False) -> dict[str, Any]:
        weather = self.get_weather_forecast(force_refresh=force_refresh)
        flood = self.get_flood_warnings(force_refresh=force_refresh)
        errors = [msg for msg in [weather.get("error"), flood.get("error")] if msg]

        elevated_locations = sum(
            1
            for location in weather.get("locations", [])
            for day in location.get("days", [])
            if day.get("risk_level") in {"moderate", "high"}
        )

        return {
            "generated_at": self._iso_now(),
            "summary": {
                "weather_locations_online": sum(1 for loc in weather.get("locations", []) if loc.get("available")),
                "weather_locations_total": len(KLANG_VALLEY_WEATHER_KEYS),
                "elevated_forecast_signals": elevated_locations,
                "flood_active_warnings": flood.get("summary", {}).get("active_warnings", 0),
                "flood_highest_severity": flood.get("summary", {}).get("highest_severity", "NORMAL"),
                "flood_stations_tracked": flood.get("summary", {}).get("total_klang_valley_stations", 0),
            },
            "weather": weather,
            "flood": flood,
            "errors": errors,
            "degraded_mode": bool(errors) or any(
                block.get("cache_status") in {
                    "bundled_fallback",
                    "stale_error",
                    "stale_empty_upstream",
                    "error",
                    "empty",
                }
                for block in (weather, flood)
            ),
        }


govmy_client = GovMyClient()
