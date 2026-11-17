from __future__ import annotations

from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta
from io import StringIO
import json
import logging
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import urlopen

import joblib
import pandas as pd
from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.responses import JSONResponse
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from zoneinfo import ZoneInfo

from services.govmy_client import govmy_client
from services.location_support import OUTSIDE_COVERAGE_WARNING_KM, SUPPORTED_LOCATIONS
from services.subscriber_repository import DuplicateActiveSubscriptionError, SubscriberRepositoryError
from services.subscription_service import (
    SubscriptionNotFoundError,
    SubscriptionService,
    SubscriptionValidationError,
)


BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
MODEL_PATH = BASE_DIR / "output" / "rf_model.joblib"
SUBSCRIBER_DATABASE_PATH = BASE_DIR / "data" / "private" / "subscribers.sqlite3"
SUBSCRIPTION_MANAGEMENT_COOKIE = "floodsense_subscription_token"
MODEL_METADATA_PATH = BASE_DIR / "output" / "rf_model_metadata.json"
FEATURE_IMPORTANCE_PATH = BASE_DIR / "output" / "feature_importance.csv"
ARCHIVE_API_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_API_URL = "https://api.open-meteo.com/v1/forecast"
OPEN_METEO_FORECAST_HORIZON_DAYS = 15
OPEN_METEO_HOURLY_VARS = [
    "precipitation",
    "rain",
    "temperature_2m",
    "relative_humidity_2m",
    "pressure_msl",
    "cloud_cover",
    "wind_speed_10m",
    "soil_moisture_0_to_7cm",
]
MALAYSIA_TIMEZONE = "Asia/Kuala_Lumpur"

logger = logging.getLogger(__name__)

LOCATION_COORDS = {
    location_name: {"lat": coordinates["latitude"], "lng": coordinates["longitude"]}
    for location_name, coordinates in SUPPORTED_LOCATIONS.items()
}

FALLBACK_MODEL_FEATURES = [
    "precipitation",
    "rain",
    "temperature_2m",
    "relative_humidity_2m",
    "pressure_msl",
    "cloud_cover",
    "wind_speed_10m",
    "soil_moisture_0_to_7cm",
    "water_level_m",
    "rain_3h",
    "rain_6h",
    "rain_12h",
    "rain_24h",
    "water_level_change_1h",
    "water_level_change_3h",
]

DEFAULT_LOCATION_BASELINES = {
    "Kajang": {
        "soil_moisture_0_to_7cm": 0.465,
        "water_level_m": 0.0,
        "rain_12h": 0.2,
        "water_level_change_1h": 0.0,
        "water_level_change_3h": 0.0,
    },
    "Klang": {
        "soil_moisture_0_to_7cm": 0.466,
        "water_level_m": 0.0,
        "rain_12h": 0.3,
        "water_level_change_1h": 0.0,
        "water_level_change_3h": 0.0,
    },
    "Kuala Lumpur": {
        "soil_moisture_0_to_7cm": 0.458,
        "water_level_m": 0.0,
        "rain_12h": 0.3,
        "water_level_change_1h": 0.0,
        "water_level_change_3h": 0.0,
    },
    "Subang Jaya": {
        "soil_moisture_0_to_7cm": 0.395,
        "water_level_m": 0.0,
        "rain_12h": 0.3,
        "water_level_change_1h": 0.0,
        "water_level_change_3h": 0.0,
    },
}


class PredictionRequest(BaseModel):
    location_name: str
    precipitation: float = Field(..., ge=0)
    temperature_2m: float
    relative_humidity_2m: float = Field(..., ge=0, le=100)
    wind_speed_10m: float = Field(..., ge=0)
    pressure_msl: float
    cloud_cover: float = Field(..., ge=0, le=100)
    rain_3h: float = Field(..., ge=0)
    rain_6h: float = Field(..., ge=0)
    rain_24h: float = Field(..., ge=0)


class BeginnerPredictionRequest(BaseModel):
    location_name: str
    target_date: str
    prediction_mode: str


class FutureWeatherRequest(BaseModel):
    target_date: str


class ForecastWeatherRequest(BaseModel):
    location_name: str
    target_date: str


class SubscriptionRequest(BaseModel):
    email: str
    location: str
    preferred_time: str
    consent_given: bool


class SubscriptionLocationUpdateRequest(BaseModel):
    location: str


class SubscriptionTimeUpdateRequest(BaseModel):
    preferred_time: str


class SubscriptionReactivateRequest(BaseModel):
    consent_given: bool


def pick_existing_file(*candidates: Path) -> Path | None:
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def classify_flood_risk(probability_pct: float, threshold: float = 0.5) -> tuple[str, str]:
    """Map model probability (0–100) to Low / Moderate / High risk labels."""
    threshold_pct = float(threshold) * 100.0
    # Prefer model threshold for High; keep Moderate as an early-warning band below it.
    if probability_pct >= max(threshold_pct, 60.0):
        return "high", "HIGH RISK"
    if probability_pct >= max(threshold_pct * 0.55, 30.0):
        return "moderate", "MODERATE RISK"
    return "low", "LOW RISK"


def load_location_baselines() -> dict[str, dict[str, float]]:
    dataset_path = pick_existing_file(
        BASE_DIR / "output" / "final_train_dataset.csv",
        BASE_DIR / "output" / "final_train_dataset_jps_events.csv",
    )
    if dataset_path is None:
        return DEFAULT_LOCATION_BASELINES

    df = pd.read_csv(dataset_path)
    required_columns = {
        "location_name",
        "soil_moisture_0_to_7cm",
        "rain_3h",
        "rain_6h",
        "rain_24h",
    }
    if not required_columns.issubset(df.columns):
        return DEFAULT_LOCATION_BASELINES

    grouped = (
        df.groupby("location_name")[
            ["soil_moisture_0_to_7cm", "rain_3h", "rain_6h", "rain_24h"]
        ]
        .median()
        .fillna(0.0)
    )

    baselines = {location: values.copy() for location, values in DEFAULT_LOCATION_BASELINES.items()}
    for location, row in grouped.iterrows():
        if location not in baselines:
            baselines[location] = {}
        baselines[location].update(
            {
                "soil_moisture_0_to_7cm": float(row.get("soil_moisture_0_to_7cm", 0.0)),
                "rain_12h": float((row.get("rain_6h", 0.0) + row.get("rain_24h", 0.0)) / 2),
                "water_level_m": baselines[location].get("water_level_m", 0.0),
                "water_level_change_1h": baselines[location].get("water_level_change_1h", 0.0),
                "water_level_change_3h": baselines[location].get("water_level_change_3h", 0.0),
            }
        )
    return baselines


def load_dashboard_model_context() -> dict[str, Any]:
    """Load display-only model context from the local training artifacts."""
    dataset_path = pick_existing_file(
        BASE_DIR / "output" / "final_train_dataset_jps_events.csv",
        BASE_DIR / "output" / "final_train_dataset.csv",
    )
    context: dict[str, Any] = {
        "dataset_period": "Unavailable",
        "locations": [],
        "class_distribution": {"labels": [], "values": []},
        "location_feature_stats": {},
        "feature_importance": [],
        "model": {"name": "Random Forest", "metrics": {}, "target_definition": "Unavailable"},
    }

    if dataset_path is not None:
        try:
            df = pd.read_csv(dataset_path, parse_dates=["timestamp"])
            available_locations = sorted(set(df["location_name"].dropna()) & set(LOCATION_COORDS))
            context["locations"] = available_locations
            if not df.empty:
                context["dataset_period"] = (
                    f"{df['timestamp'].min().date().isoformat()} to {df['timestamp'].max().date().isoformat()}"
                )
            target_column = next(
                (name for name in ["target_binary_t_plus_1h", "daily_flood_event_condition", "flood_event"] if name in df.columns),
                None,
            )
            if target_column is not None:
                counts = df[target_column].value_counts().reindex([0, 1], fill_value=0)
                context["class_distribution"] = {
                    "labels": ["No recorded flood-event condition", "Recorded flood-event condition"],
                    "values": [int(counts[0]), int(counts[1])],
                }
            stats_features = [
                feature for feature in ["rain_3h", "rain_6h", "rain_12h", "rain_24h", "soil_moisture_0_to_7cm"]
                if feature in df.columns
            ]
            for location, group in df.groupby("location_name"):
                if location not in available_locations:
                    continue
                context["location_feature_stats"][location] = {
                    feature: {
                        "median": round(float(group[feature].quantile(0.5)), 3),
                        "upper_quartile": round(float(group[feature].quantile(0.75)), 3),
                    }
                    for feature in stats_features
                }
        except Exception:
            logger.exception("Could not load dashboard dataset context from %s", dataset_path)

    if FEATURE_IMPORTANCE_PATH.exists():
        try:
            importance = pd.read_csv(FEATURE_IMPORTANCE_PATH)
            context["feature_importance"] = [
                {"feature": str(row.feature), "importance": round(float(row.importance), 6)}
                for row in importance.head(12).itertuples(index=False)
            ]
        except Exception:
            logger.exception("Could not load feature importance artifact")

    if MODEL_METADATA_PATH.exists():
        try:
            metadata = json.loads(MODEL_METADATA_PATH.read_text(encoding="utf-8"))
            test_metrics = metadata.get("test_metrics", {})
            context["model"] = {
                "name": "Random Forest high-recall classifier",
                "metrics": {key: round(float(value), 4) for key, value in test_metrics.items()},
                "target_definition": (
                    "A binary flood-risk condition derived from state/day JPS flood-event labels; "
                    "it is not a confirmed, station-specific hourly flood event."
                ),
            }
        except Exception:
            logger.exception("Could not load model metadata artifact")
    return context


def build_explanation_indicators(
    input_frame: pd.DataFrame,
    location_name: str,
    context: dict[str, Any],
) -> list[dict[str, Any]]:
    feature_labels = {
        "rain_3h": ("Rain in the last 3 hours", "mm"),
        "rain_6h": ("Rain in the last 6 hours", "mm"),
        "rain_12h": ("Rain in the last 12 hours", "mm"),
        "rain_24h": ("Rain in the last 24 hours", "mm"),
        "soil_moisture_0_to_7cm": ("Surface soil moisture", "m³/m³"),
    }
    stats = context.get("location_feature_stats", {}).get(location_name, {})
    indicators: list[dict[str, Any]] = []
    for item in context.get("feature_importance", []):
        feature = item["feature"]
        if feature not in feature_labels or feature not in input_frame.columns or feature not in stats:
            continue
        value = float(input_frame.iloc[0][feature])
        typical = float(stats[feature]["median"])
        upper = float(stats[feature]["upper_quartile"])
        relative_level = "higher than the location's typical training value" if value >= upper else (
            "below the location's typical training value" if value < typical else "close to the location's typical training value"
        )
        label, unit = feature_labels[feature]
        indicators.append({
            "feature": feature,
            "label": label,
            "value": round(value, 2),
            "unit": unit,
            "relative_level": relative_level,
            "global_importance": item["importance"],
        })
        if len(indicators) == 3:
            break
    return indicators


def plain_language_explanation(risk_level: str, indicators: list[dict[str, Any]]) -> str:
    higher = [item["label"].lower() for item in indicators if item["relative_level"].startswith("higher")]
    if risk_level in {"high", "moderate"} and higher:
        return (
            "Elevated risk was detected from the selected weather inputs. "
            f"{', '.join(higher[:2]).capitalize()} was higher than typical in the training data for this location."
        )
    if risk_level in {"high", "moderate"}:
        return "The selected weather conditions produced an elevated flood-risk estimate."
    return "The selected weather conditions produced a low flood-risk estimate."


def resolve_model_features(model: Any | None) -> list[str]:
    if isinstance(model, dict) and "features" in model:
        return [str(name) for name in model["features"]]
    if model is not None and hasattr(model, "feature_names_in_"):
        return [str(name) for name in model.feature_names_in_]
    if model is not None and hasattr(model, "n_features_in_"):
        return FALLBACK_MODEL_FEATURES[: int(model.n_features_in_)]
    return FALLBACK_MODEL_FEATURES


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = None
    app.state.model_threshold = 0.5
    app.state.model_features = FALLBACK_MODEL_FEATURES
    app.state.location_baselines = load_location_baselines()
    app.state.dashboard_model_context = load_dashboard_model_context()
    app.state.subscription_service = SubscriptionService(SUBSCRIBER_DATABASE_PATH)
    app.state.subscription_available = True
    try:
        app.state.subscription_service.initialise()
    except SubscriberRepositoryError:
        app.state.subscription_available = False
        logger.exception("Optional subscriber database could not be initialised")

    if MODEL_PATH.exists():
        loaded = joblib.load(MODEL_PATH)
        if isinstance(loaded, dict) and "model" in loaded:
            app.state.model = loaded["model"]
            app.state.model_threshold = float(loaded.get("threshold", 0.5))
            app.state.model_features = resolve_model_features(loaded)
        else:
            app.state.model = loaded
            app.state.model_features = resolve_model_features(app.state.model)

    yield


app = FastAPI(title="FloodSense MY", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def build_feature_row(payload: PredictionRequest, model_features: list[str], baselines: dict[str, dict[str, float]]) -> pd.DataFrame:
    location_defaults = baselines.get(payload.location_name, {})
    feature_values: dict[str, float] = {
        "precipitation": payload.precipitation,
        "rain": payload.precipitation,
        "temperature_2m": payload.temperature_2m,
        "relative_humidity_2m": payload.relative_humidity_2m,
        "pressure_msl": payload.pressure_msl,
        "cloud_cover": payload.cloud_cover,
        "wind_speed_10m": payload.wind_speed_10m,
        "soil_moisture_0_to_7cm": float(location_defaults.get("soil_moisture_0_to_7cm", 0.0)),
        "water_level_m": float(location_defaults.get("water_level_m", 0.0)),
        "rain_3h": payload.rain_3h,
        "rain_6h": payload.rain_6h,
        "rain_12h": float(location_defaults.get("rain_12h", payload.rain_6h)),
        "rain_24h": payload.rain_24h,
        "water_level_change_1h": float(location_defaults.get("water_level_change_1h", 0.0)),
        "water_level_change_3h": float(location_defaults.get("water_level_change_3h", 0.0)),
    }

    ordered_values = {feature: float(feature_values.get(feature, 0.0)) for feature in model_features}
    return pd.DataFrame([ordered_values], columns=model_features)


def detect_date_column(df: pd.DataFrame) -> str | None:
    for candidate in ["timestamp", "date", "datetime", "time"]:
        if candidate in df.columns:
            return candidate
    return None


def detect_target_column(df: pd.DataFrame) -> str | None:
    for candidate in ["target_binary_t_plus_1h", "flood_event", "flood_risk", "target"]:
        if candidate in df.columns:
            return candidate
    return None


def detect_precip_column(df: pd.DataFrame) -> str | None:
    for candidate in ["precipitation", "rain", "rain_3h", "rain_24h"]:
        if candidate in df.columns:
            return candidate
    return None


def malaysia_today() -> date:
    return datetime.now(ZoneInfo(MALAYSIA_TIMEZONE)).date()


def forecast_max_date() -> date:
    return malaysia_today() + timedelta(days=OPEN_METEO_FORECAST_HORIZON_DAYS)


def beginner_date_limits() -> dict[str, str]:
    today = malaysia_today()
    return {
        "historical_min": "2018-01-01",
        "historical_max": (today - timedelta(days=1)).isoformat(),
        "forecast_min": today.isoformat(),
        "forecast_max": forecast_max_date().isoformat(),
        "today": today.isoformat(),
    }


def _parse_open_meteo_http_error(exc: HTTPError) -> str:
    try:
        body = json.loads(exc.read().decode("utf-8"))
        if isinstance(body, dict) and body.get("reason"):
            return str(body["reason"])
    except Exception:
        pass
    return f"Open-Meteo returned HTTP {exc.code}."


def fetch_open_meteo_json(base_url: str, params: dict[str, Any]) -> dict[str, Any]:
    query = urlencode(params)
    try:
        with urlopen(f"{base_url}?{query}", timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        reason = _parse_open_meteo_http_error(exc)
        raise HTTPException(
            status_code=502,
            detail=f"Weather data unavailable from Open-Meteo: {reason}",
        ) from exc
    except URLError as exc:
        raise HTTPException(
            status_code=502,
            detail="Weather data unavailable: could not reach Open-Meteo. Check your network connection and try again.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Weather data unavailable: {exc}",
        ) from exc


def fetch_open_meteo_hourly(location_name: str, selected_date: date, prediction_mode: str) -> pd.DataFrame:
    coords = LOCATION_COORDS[location_name]
    today = malaysia_today()

    if prediction_mode == "historical":
        if selected_date < date(2018, 1, 1) or selected_date >= today:
            raise HTTPException(
                status_code=400,
                detail=f"Historical mode supports dates from 2018-01-01 to {(today - timedelta(days=1)).isoformat()}.",
            )
        start_date = selected_date - timedelta(days=1)
        params: dict[str, Any] = {
            "latitude": round(coords["lat"], 4),
            "longitude": round(coords["lng"], 4),
            "start_date": start_date.isoformat(),
            "end_date": selected_date.isoformat(),
            "hourly": ",".join(OPEN_METEO_HOURLY_VARS),
            "timezone": MALAYSIA_TIMEZONE,
        }
        payload = fetch_open_meteo_json(ARCHIVE_API_URL, params)
    elif prediction_mode == "forecast":
        forecast_max = forecast_max_date()
        if selected_date < today or selected_date > forecast_max:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"Forecast mode supports dates from {today.isoformat()} to "
                    f"{forecast_max.isoformat()} (Open-Meteo 15-day horizon)."
                ),
            )
        days_ahead = (selected_date - today).days
        params = {
            "latitude": round(coords["lat"], 4),
            "longitude": round(coords["lng"], 4),
            "hourly": ",".join(OPEN_METEO_HOURLY_VARS),
            "timezone": MALAYSIA_TIMEZONE,
            "past_days": 1,
            "forecast_days": min(days_ahead + 1, OPEN_METEO_FORECAST_HORIZON_DAYS + 1),
        }
        payload = fetch_open_meteo_json(FORECAST_API_URL, params)
    else:
        raise HTTPException(status_code=400, detail="Unsupported prediction mode.")

    if "hourly" not in payload:
        raise HTTPException(status_code=502, detail="Open-Meteo response did not include hourly weather data.")

    hourly = pd.DataFrame(payload["hourly"])
    if hourly.empty:
        raise HTTPException(status_code=502, detail="Open-Meteo returned empty hourly data.")

    hourly.rename(columns={"time": "timestamp"}, inplace=True)
    hourly["timestamp"] = pd.to_datetime(hourly["timestamp"])
    hourly["location_name"] = location_name
    return hourly


def build_open_meteo_feature_rows(
    weather_df: pd.DataFrame,
    location_name: str,
    model_features: list[str],
    baselines: dict[str, dict[str, float]],
) -> tuple[pd.DataFrame, pd.DataFrame]:
    location_defaults = baselines.get(location_name, {})
    weather_df = weather_df.sort_values(["location_name", "timestamp"]).copy()
    by_loc = weather_df.groupby("location_name", group_keys=False)
    weather_df["rain_3h"] = by_loc["precipitation"].rolling(3).sum().reset_index(level=0, drop=True)
    weather_df["rain_6h"] = by_loc["precipitation"].rolling(6).sum().reset_index(level=0, drop=True)
    weather_df["rain_12h"] = by_loc["precipitation"].rolling(12).sum().reset_index(level=0, drop=True)
    weather_df["rain_24h"] = by_loc["precipitation"].rolling(24).sum().reset_index(level=0, drop=True)
    weather_df["water_level_m"] = float(location_defaults.get("water_level_m", 0.0))
    weather_df["water_level_change_1h"] = float(location_defaults.get("water_level_change_1h", 0.0))
    weather_df["water_level_change_3h"] = float(location_defaults.get("water_level_change_3h", 0.0))

    available = weather_df.dropna(subset=[feature for feature in ["rain_3h", "rain_6h", "rain_12h", "rain_24h"] if feature in model_features]).copy()
    feature_frame = available.reindex(columns=model_features).copy()
    return pd.DataFrame(feature_frame, columns=model_features), available


def summarize_forecast_day(location_name: str, selected_date: date) -> dict[str, Any]:
    weather_df = fetch_open_meteo_hourly(location_name, selected_date, "forecast")
    day_rows = weather_df.loc[weather_df["timestamp"].dt.date == selected_date].copy()
    if day_rows.empty:
        raise HTTPException(
            status_code=400,
            detail=f"No forecast weather data available for {location_name} on {selected_date.isoformat()}.",
        )

    peak_idx = day_rows["precipitation"].astype(float).idxmax()
    peak_row = day_rows.loc[peak_idx]
    day_total_precipitation = float(day_rows["precipitation"].fillna(0.0).sum())
    day_max_temperature = float(day_rows["temperature_2m"].fillna(0.0).max())

    return {
        "location": location_name,
        "coordinates": LOCATION_COORDS[location_name],
        "peak_hour": pd.to_datetime(peak_row["timestamp"]).strftime("%Y-%m-%d %H:%M"),
        "precipitation": round(float(peak_row["precipitation"]), 2),
        "temperature_2m": round(float(peak_row["temperature_2m"]), 2),
        "relative_humidity_2m": round(float(peak_row["relative_humidity_2m"]), 2),
        "wind_speed_10m": round(float(peak_row["wind_speed_10m"]), 2),
        "pressure_msl": round(float(peak_row["pressure_msl"]), 2),
        "cloud_cover": round(float(peak_row["cloud_cover"]), 2),
        "rain": round(float(peak_row["rain"]), 2),
        "day_total_precipitation": round(day_total_precipitation, 2),
        "day_max_temperature": round(day_max_temperature, 2),
    }


@app.get("/", response_class=HTMLResponse)
async def landing_page(request: Request):
    return templates.TemplateResponse(request, "landing.html", {"page": "landing"})


@app.get("/home")
async def home_redirect():
    return RedirectResponse(url="/dashboard", status_code=307)


@app.get("/dashboard", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request, "home.html", {"page": "home", "locations": LOCATION_COORDS})


@app.get("/api/dashboard/live")
async def dashboard_live(refresh: bool = False):
    return govmy_client.get_dashboard_payload(force_refresh=refresh)


@app.get("/predict", response_class=HTMLResponse)
async def predict_page(request: Request):
    available_locations = request.app.state.dashboard_model_context.get("locations") or sorted(LOCATION_COORDS)
    return templates.TemplateResponse(
        request,
        "predict.html",
        {
            "page": "predict",
            "locations": {name: LOCATION_COORDS[name] for name in available_locations},
            "beginner_dates": beginner_date_limits(),
            "location_detection": {"outside_coverage_warning_km": OUTSIDE_COVERAGE_WARNING_KM},
        },
    )


@app.get("/api/model-info")
async def model_info(request: Request):
    """Return local training artifacts for public-facing dashboard context."""
    return request.app.state.dashboard_model_context


def subscription_service_or_error(request: Request) -> SubscriptionService:
    if not getattr(request.app.state, "subscription_available", False):
        raise HTTPException(status_code=503, detail="Subscriptions are temporarily unavailable. Predictions are not affected.")
    return request.app.state.subscription_service


def subscription_error_response(exc: Exception) -> HTTPException:
    if isinstance(exc, SubscriptionValidationError):
        return HTTPException(status_code=400, detail=str(exc))
    if isinstance(exc, DuplicateActiveSubscriptionError):
        return HTTPException(status_code=409, detail="You already have an active subscription for this location.")
    if isinstance(exc, SubscriptionNotFoundError):
        return HTTPException(status_code=404, detail="No local subscription-management session is available.")
    logger.exception("Optional subscription operation failed")
    return HTTPException(status_code=503, detail="Subscriptions are temporarily unavailable. Predictions are not affected.")


@app.post("/api/subscriptions")
async def create_subscription(payload: SubscriptionRequest, request: Request):
    try:
        subscription, token = subscription_service_or_error(request).subscribe(
            email=payload.email,
            location=payload.location,
            preferred_time=payload.preferred_time,
            consent_given=payload.consent_given,
        )
    except (SubscriptionValidationError, DuplicateActiveSubscriptionError, SubscriberRepositoryError) as exc:
        raise subscription_error_response(exc) from None
    response = JSONResponse({"message": "Your optional daily update subscription is active.", "subscription": subscription})
    response.set_cookie(
        key=SUBSCRIPTION_MANAGEMENT_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        max_age=60 * 60 * 24 * 365,
    )
    return response


@app.get("/api/subscriptions/manage")
async def get_subscription_management(request: Request):
    try:
        subscription = subscription_service_or_error(request).get_managed_subscription(
            request.cookies.get(SUBSCRIPTION_MANAGEMENT_COOKIE)
        )
        return {"subscription": subscription}
    except (SubscriptionNotFoundError, SubscriberRepositoryError) as exc:
        raise subscription_error_response(exc) from None


@app.patch("/api/subscriptions/manage/location")
async def update_subscription_location(payload: SubscriptionLocationUpdateRequest, request: Request):
    try:
        subscription = subscription_service_or_error(request).update_location(
            token=request.cookies.get(SUBSCRIPTION_MANAGEMENT_COOKIE), location=payload.location
        )
        return {"message": "Preferred location updated.", "subscription": subscription}
    except (SubscriptionValidationError, SubscriptionNotFoundError, DuplicateActiveSubscriptionError, SubscriberRepositoryError) as exc:
        raise subscription_error_response(exc) from None


@app.patch("/api/subscriptions/manage/time")
async def update_subscription_time(payload: SubscriptionTimeUpdateRequest, request: Request):
    try:
        subscription = subscription_service_or_error(request).update_preferred_time(
            token=request.cookies.get(SUBSCRIPTION_MANAGEMENT_COOKIE), preferred_time=payload.preferred_time
        )
        return {"message": "Preferred daily delivery time updated.", "subscription": subscription}
    except (SubscriptionValidationError, SubscriptionNotFoundError, SubscriberRepositoryError) as exc:
        raise subscription_error_response(exc) from None


@app.delete("/api/subscriptions/manage")
async def unsubscribe(request: Request):
    try:
        subscription = subscription_service_or_error(request).unsubscribe(
            token=request.cookies.get(SUBSCRIPTION_MANAGEMENT_COOKIE)
        )
        return {"message": "Your subscription is inactive. You can reactivate it in this browser.", "subscription": subscription}
    except (SubscriptionNotFoundError, SubscriberRepositoryError) as exc:
        raise subscription_error_response(exc) from None


@app.post("/api/subscriptions/manage/reactivate")
async def reactivate_subscription(payload: SubscriptionReactivateRequest, request: Request):
    try:
        subscription = subscription_service_or_error(request).reactivate(
            token=request.cookies.get(SUBSCRIPTION_MANAGEMENT_COOKIE), consent_given=payload.consent_given
        )
        return {"message": "Your subscription is active again.", "subscription": subscription}
    except (SubscriptionValidationError, SubscriptionNotFoundError, SubscriberRepositoryError) as exc:
        raise subscription_error_response(exc) from None


@app.get("/unsubscribe", response_class=HTMLResponse)
async def unsubscribe_from_email(token: str, request: Request):
    """Secure token-only unsubscribe route used by Phase 3 email messages."""
    try:
        subscription_service_or_error(request).unsubscribe(token=token)
    except (SubscriptionNotFoundError, SubscriberRepositoryError):
        pass
    return HTMLResponse(
        "<html><body><h1>FloodSense MY</h1><p>If this subscription was active, it is now inactive. "
        "This academic prototype does not send official flood warnings.</p></body></html>"
    )


@app.get("/explorer", response_class=HTMLResponse)
async def explorer_page(request: Request):
    return templates.TemplateResponse(request, "explorer.html", {"page": "explorer"})


@app.get("/about", response_class=HTMLResponse)
async def about_page(request: Request):
    return templates.TemplateResponse(request, "about.html", {"page": "about"})


@app.post("/api/predict")
async def predict(payload: PredictionRequest, request: Request):
    model = request.app.state.model
    if model is None:
        raise HTTPException(status_code=404, detail="Model not trained yet. Run script 04 first.")
    if payload.location_name not in LOCATION_COORDS:
        raise HTTPException(status_code=400, detail="Unsupported location selected.")

    model_features = request.app.state.model_features
    threshold = float(getattr(request.app.state, "model_threshold", 0.5))
    baselines = request.app.state.location_baselines
    input_frame = build_feature_row(payload, model_features, baselines)

    flood_probability = float(model.predict_proba(input_frame)[0][1]) if hasattr(model, "predict_proba") else 0.0
    probability_pct = round(flood_probability * 100, 2)
    risk_level, risk_label = classify_flood_risk(probability_pct, threshold)
    confidence = flood_probability if risk_level == "high" else (1 - flood_probability)
    indicators = build_explanation_indicators(input_frame, payload.location_name, request.app.state.dashboard_model_context)

    return {
        "risk_label": risk_label,
        "risk_level": risk_level,
        "confidence": round(confidence * 100, 2),
        "probability": probability_pct,
        "location": payload.location_name,
        "coordinates": LOCATION_COORDS[payload.location_name],
        "model_features_used": model_features,
        "threshold_used": round(threshold, 4),
        "prediction_timestamp": datetime.now(ZoneInfo(MALAYSIA_TIMEZONE)).isoformat(),
        "plain_language_explanation": plain_language_explanation(risk_level, indicators),
        "explanation_indicators": indicators,
        "weather_snapshot": {
            "precipitation": round(float(payload.precipitation), 2),
            "temperature_2m": round(float(payload.temperature_2m), 2),
            "relative_humidity_2m": round(float(payload.relative_humidity_2m), 2),
            "wind_speed_10m": round(float(payload.wind_speed_10m), 2),
            "pressure_msl": round(float(payload.pressure_msl), 2),
            "cloud_cover": round(float(payload.cloud_cover), 2),
            "rain_3h": round(float(payload.rain_3h), 2),
            "rain_6h": round(float(payload.rain_6h), 2),
            "rain_24h": round(float(payload.rain_24h), 2),
        },
    }


@app.post("/api/predict-beginner")
async def predict_beginner(payload: BeginnerPredictionRequest, request: Request):
    model = request.app.state.model
    if model is None:
        raise HTTPException(status_code=404, detail="Model not trained yet. Run script 04 first.")
    if payload.location_name not in LOCATION_COORDS:
        raise HTTPException(status_code=400, detail="Unsupported location selected.")

    try:
        selected_date = date.fromisoformat(payload.target_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.") from None

    model_features = request.app.state.model_features
    threshold = float(getattr(request.app.state, "model_threshold", 0.5))
    baselines = request.app.state.location_baselines
    weather_df = fetch_open_meteo_hourly(payload.location_name, selected_date, payload.prediction_mode)
    feature_rows, enriched_rows = build_open_meteo_feature_rows(weather_df, payload.location_name, model_features, baselines)

    day_mask = enriched_rows["timestamp"].dt.date == selected_date
    day_rows = enriched_rows.loc[day_mask].copy()
    day_feature_rows = feature_rows.loc[day_mask].copy()
    if day_rows.empty or day_feature_rows.empty:
        raise HTTPException(status_code=400, detail="Not enough hourly weather data available for the selected date.")

    probabilities = model.predict_proba(day_feature_rows)[:, 1] if hasattr(model, "predict_proba") else pd.Series([0.0] * len(day_feature_rows))
    day_rows["probability"] = probabilities
    peak_idx = day_rows["probability"].astype(float).idxmax()
    peak_row = day_rows.loc[peak_idx]
    flood_probability = float(peak_row["probability"])
    probability_pct = round(flood_probability * 100, 2)
    risk_level, risk_label = classify_flood_risk(probability_pct, threshold)
    confidence = flood_probability if risk_level == "high" else (1 - flood_probability)

    weather_snapshot = {
        "precipitation": round(float(peak_row["precipitation"]), 2),
        "temperature_2m": round(float(peak_row["temperature_2m"]), 2),
        "relative_humidity_2m": round(float(peak_row["relative_humidity_2m"]), 2),
        "wind_speed_10m": round(float(peak_row["wind_speed_10m"]), 2),
        "pressure_msl": round(float(peak_row["pressure_msl"]), 2),
        "cloud_cover": round(float(peak_row["cloud_cover"]), 2),
        "rain_3h": round(float(peak_row["rain_3h"]), 2),
        "rain_6h": round(float(peak_row["rain_6h"]), 2),
        "rain_24h": round(float(peak_row["rain_24h"]), 2),
    }

    day_total_precipitation = round(float(day_rows["precipitation"].fillna(0.0).sum()), 2)
    day_max_temperature = round(float(day_rows["temperature_2m"].fillna(0.0).max()), 2)
    day_max_humidity = round(float(day_rows["relative_humidity_2m"].fillna(0.0).max()), 2)
    peak_input_frame = day_feature_rows.loc[[peak_idx]].copy()
    indicators = build_explanation_indicators(
        peak_input_frame,
        payload.location_name,
        request.app.state.dashboard_model_context,
    )
    hourly_profile = [
        {
            "timestamp": pd.to_datetime(row.timestamp).strftime("%Y-%m-%d %H:%M"),
            "precipitation": round(float(row.precipitation), 2),
            "rain_3h": round(float(row.rain_3h), 2),
            "rain_6h": round(float(row.rain_6h), 2),
            "rain_24h": round(float(row.rain_24h), 2),
            "probability": round(float(row.probability) * 100, 2),
        }
        for row in day_rows.itertuples(index=False)
    ]

    return {
        "risk_label": risk_label,
        "risk_level": risk_level,
        "confidence": round(confidence * 100, 2),
        "probability": probability_pct,
        "location": payload.location_name,
        "coordinates": LOCATION_COORDS[payload.location_name],
        "threshold_used": round(threshold, 4),
        "prediction_timestamp": datetime.now(ZoneInfo(MALAYSIA_TIMEZONE)).isoformat(),
        "plain_language_explanation": plain_language_explanation(risk_level, indicators),
        "explanation_indicators": indicators,
        "hourly_profile": hourly_profile,
        "prediction_mode": payload.prediction_mode,
        "target_date": payload.target_date,
        "peak_hour": pd.to_datetime(peak_row["timestamp"]).strftime("%Y-%m-%d %H:%M"),
        "evaluated_hours": int(len(day_rows)),
        "weather_snapshot": weather_snapshot,
        "day_total_precipitation": day_total_precipitation,
        "day_max_temperature": day_max_temperature,
        "day_max_humidity": day_max_humidity,
        "precipitation": weather_snapshot["precipitation"],
        "temperature_2m": weather_snapshot["temperature_2m"],
        "relative_humidity_2m": weather_snapshot["relative_humidity_2m"],
        "wind_speed_10m": weather_snapshot["wind_speed_10m"],
        "pressure_msl": weather_snapshot["pressure_msl"],
        "cloud_cover": weather_snapshot["cloud_cover"],
    }


@app.post("/api/forecast-weather")
async def forecast_weather(payload: ForecastWeatherRequest):
    if payload.location_name not in LOCATION_COORDS:
        raise HTTPException(status_code=400, detail="Unsupported location selected.")

    try:
        selected_date = date.fromisoformat(payload.target_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.") from None

    today = malaysia_today()
    forecast_max = forecast_max_date()
    if selected_date < today or selected_date > forecast_max:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Forecast weather supports dates from {today.isoformat()} to "
                f"{forecast_max.isoformat()} (Open-Meteo 15-day horizon)."
            ),
        )

    summary = summarize_forecast_day(payload.location_name, selected_date)
    return {
        "target_date": payload.target_date,
        **summary,
    }


@app.post("/api/future-weather")
async def future_weather(payload: FutureWeatherRequest):
    try:
        selected_date = date.fromisoformat(payload.target_date)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.") from None

    today = malaysia_today()
    forecast_max = forecast_max_date()
    if selected_date < today or selected_date > forecast_max:
        raise HTTPException(
            status_code=400,
            detail=(
                f"Future weather supports dates from {today.isoformat()} to "
                f"{forecast_max.isoformat()} (Open-Meteo 15-day horizon)."
            ),
        )

    location_summaries = [summarize_forecast_day(location_name, selected_date) for location_name in LOCATION_COORDS]
    wettest_location = max(location_summaries, key=lambda row: float(row["day_total_precipitation"]))

    return {
        "target_date": payload.target_date,
        "locations": location_summaries,
        "wettest_location": wettest_location["location"],
        "max_day_total_precipitation": wettest_location["day_total_precipitation"],
    }


@app.post("/api/upload")
async def upload_dataset(file: UploadFile = File(...)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a CSV file.")

    content = await file.read()
    try:
        df = pd.read_csv(StringIO(content.decode("utf-8")))
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Unable to decode CSV as UTF-8.") from None
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {exc}") from exc

    if df.empty:
        raise HTTPException(status_code=400, detail="Uploaded CSV is empty.")

    date_column = detect_date_column(df)
    target_column = detect_target_column(df)
    precip_column = detect_precip_column(df)

    date_range = {"start": None, "end": None}
    if date_column is not None:
        date_series = pd.to_datetime(df[date_column], errors="coerce").dropna()
        if not date_series.empty:
            date_range = {
                "start": date_series.min().strftime("%Y-%m-%d %H:%M:%S"),
                "end": date_series.max().strftime("%Y-%m-%d %H:%M:%S"),
            }

    if target_column is not None:
        class_counts = df[target_column].fillna("Unknown").astype(str).value_counts().sort_index()
    else:
        class_counts = pd.Series({"Unavailable": len(df)})

    numeric_df = df.select_dtypes(include="number").copy()
    numeric_candidates = [col for col in numeric_df.columns if col != target_column]
    if target_column in numeric_df.columns and len(numeric_candidates) >= 1:
        ranked = (
            numeric_df[numeric_candidates]
            .corrwith(numeric_df[target_column])
            .abs()
            .sort_values(ascending=False)
            .head(10)
            .index
            .tolist()
        )
    else:
        ranked = numeric_candidates[:10]

    corr_features = ranked[:10]
    corr_matrix = numeric_df[corr_features].corr().fillna(0.0) if corr_features else pd.DataFrame()

    time_series: list[dict[str, Any]] = []
    if date_column is not None and precip_column is not None:
        ts_frame = df[[date_column, precip_column] + ([target_column] if target_column else [])].copy()
        ts_frame[date_column] = pd.to_datetime(ts_frame[date_column], errors="coerce")
        ts_frame = ts_frame.dropna(subset=[date_column]).sort_values(date_column).head(1500)
        risk_col = target_column if target_column else None
        for _, row in ts_frame.iterrows():
            risk_value = row[risk_col] if risk_col else "N/A"
            time_series.append(
                {
                    "timestamp": row[date_column].strftime("%Y-%m-%d %H:%M:%S"),
                    "precipitation": float(row[precip_column]) if pd.notna(row[precip_column]) else 0.0,
                    "flood_risk": str(risk_value),
                }
            )

    return {
        "row_count": int(len(df)),
        "date_range": date_range,
        "target_column": target_column,
        "class_balance": {
            "labels": class_counts.index.tolist(),
            "values": [int(value) for value in class_counts.tolist()],
        },
        "correlation_matrix": {
            "features": corr_features,
            "values": corr_matrix.round(3).values.tolist() if not corr_matrix.empty else [],
        },
        "time_series": time_series,
        "precipitation_column": precip_column,
    }
