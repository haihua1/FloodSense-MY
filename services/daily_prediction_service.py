"""Reuse the dashboard's weather and model feature pipeline for daily emails."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any, Callable

import joblib
import pandas as pd

from main import (
    MODEL_PATH,
    build_open_meteo_feature_rows,
    classify_flood_risk,
    fetch_open_meteo_hourly,
    load_location_baselines,
    resolve_model_features,
)
from services.location_support import SUPPORTED_LOCATIONS


class DailyPredictionError(RuntimeError):
    """A daily prediction could not be produced safely."""


@dataclass(frozen=True)
class DailyPrediction:
    location: str
    local_date: str
    risk_label: str
    risk_level: str
    probability_percent: float
    weather_timestamp: str
    weather_source: str
    weather_summary: str
    rainfall_3h: float
    rainfall_6h: float
    rainfall_24h: float
    temperature_c: float
    humidity_percent: float
    wind_speed_kmh: float
    explanation: str


class DailyPredictionService:
    def __init__(
        self,
        *,
        model_path=MODEL_PATH,
        weather_fetcher: Callable[[str, date, str], pd.DataFrame] = fetch_open_meteo_hourly,
    ):
        self.model_path = model_path
        self.weather_fetcher = weather_fetcher
        self._model: Any | None = None
        self._model_features: list[str] | None = None
        self._threshold = 0.5
        self._baselines: dict[str, dict[str, float]] | None = None

    def _load_model(self) -> None:
        if self._model is not None:
            return
        try:
            loaded = joblib.load(self.model_path)
        except Exception as exc:
            raise DailyPredictionError("model_loading_failed") from exc
        self._model = loaded.get("model") if isinstance(loaded, dict) else loaded
        self._model_features = resolve_model_features(loaded)
        self._threshold = float(loaded.get("threshold", 0.5)) if isinstance(loaded, dict) else 0.5
        if self._model is None or not hasattr(self._model, "predict_proba"):
            raise DailyPredictionError("model_prediction_unavailable")
        self._baselines = load_location_baselines()

    @staticmethod
    def _explanation(risk_level: str, rain_24h: float, rain_6h: float) -> str:
        if risk_level in {"high", "moderate"} and rain_24h > 0:
            return (
                "The model detected elevated flood risk from the combined weather inputs. "
                "Recent accumulated rainfall was one of the available supporting indicators; it is not proof of causation."
            )
        if risk_level in {"high", "moderate"}:
            return "The prediction is based on the combined rainfall and weather variables processed by the trained model."
        return "The selected weather inputs produced a low predicted risk. Low predicted risk does not guarantee that flooding will not occur."

    def predict_for_location(self, location: str, local_date: date) -> DailyPrediction:
        if location not in SUPPORTED_LOCATIONS:
            raise DailyPredictionError("unsupported_location")
        self._load_model()
        try:
            weather = self.weather_fetcher(location, local_date, "forecast")
        except Exception as exc:
            raise DailyPredictionError("weather_data_unavailable") from exc
        if weather.empty or "timestamp" not in weather.columns:
            raise DailyPredictionError("weather_data_incomplete")
        try:
            feature_rows, enriched_rows = build_open_meteo_feature_rows(
                weather, location, self._model_features or [], self._baselines or {}
            )
        except Exception as exc:
            raise DailyPredictionError("model_input_incomplete") from exc
        day_mask = enriched_rows["timestamp"].dt.date == local_date
        day_rows = enriched_rows.loc[day_mask].copy()
        day_features = feature_rows.loc[day_mask].copy()
        if day_rows.empty or day_features.empty:
            raise DailyPredictionError("model_input_incomplete")
        missing_features = [feature for feature in self._model_features or [] if feature not in day_features.columns]
        if missing_features or day_features.isna().any().any():
            raise DailyPredictionError("model_input_incomplete")
        try:
            probabilities = self._model.predict_proba(day_features)[:, 1]
        except Exception as exc:
            raise DailyPredictionError("model_prediction_failed") from exc
        day_rows["probability"] = probabilities
        peak_index = day_rows["probability"].astype(float).idxmax()
        peak = day_rows.loc[peak_index]
        probability_percent = round(float(peak["probability"]) * 100, 2)
        risk_level, risk_label = classify_flood_risk(probability_percent, self._threshold)
        rain_3h = round(float(peak["rain_3h"]), 2)
        rain_6h = round(float(peak["rain_6h"]), 2)
        rain_24h = round(float(peak["rain_24h"]), 2)
        temperature = round(float(peak["temperature_2m"]), 1)
        humidity = round(float(peak["relative_humidity_2m"]), 1)
        wind = round(float(peak["wind_speed_10m"]), 1)
        summary = f"Forecast peak rainfall is {float(peak['precipitation']):.1f} mm/hour; temperature {temperature:.1f}°C."
        return DailyPrediction(
            location=location,
            local_date=local_date.isoformat(),
            risk_label=risk_label.title(),
            risk_level=risk_level,
            probability_percent=probability_percent,
            weather_timestamp=pd.to_datetime(peak["timestamp"]).strftime("%Y-%m-%d %H:%M"),
            weather_source="Open-Meteo forecast API",
            weather_summary=summary,
            rainfall_3h=rain_3h,
            rainfall_6h=rain_6h,
            rainfall_24h=rain_24h,
            temperature_c=temperature,
            humidity_percent=humidity,
            wind_speed_kmh=wind,
            explanation=self._explanation(risk_level, rain_24h, rain_6h),
        )
