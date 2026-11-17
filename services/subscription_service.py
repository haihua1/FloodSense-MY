"""Validation and application logic for the optional Phase 2 subscription feature."""

from __future__ import annotations

import re
import secrets
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from services.location_support import SUPPORTED_LOCATIONS
from services.subscriber_repository import (
    DuplicateActiveSubscriptionError,
    SubscriberRepository,
    SubscriberRepositoryError,
)


MALAYSIA_TIMEZONE = "Asia/Kuala_Lumpur"
EMAIL_PATTERN = re.compile(r"^[^\s@]+@[^\s@]+$")
TIME_PATTERN = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")


class SubscriptionValidationError(ValueError):
    """Raised when an optional subscription request is invalid."""


class SubscriptionNotFoundError(LookupError):
    """Raised when the browser does not hold a valid management token."""


def mask_email(email: str) -> str:
    local, _, domain = email.partition("@")
    return f"{local[:1]}***@{domain}" if domain else "***"


def normalize_email(value: str) -> str:
    email = str(value or "").strip().casefold()
    if not email or len(email) > 254 or not EMAIL_PATTERN.fullmatch(email):
        raise SubscriptionValidationError("Enter a valid email address.")
    return email


def validate_location(location: str) -> str:
    if location not in SUPPORTED_LOCATIONS:
        raise SubscriptionValidationError("Select a supported location.")
    return location


def validate_preferred_time(value: str) -> str:
    preferred_time = str(value or "").strip()
    if not TIME_PATTERN.fullmatch(preferred_time):
        raise SubscriptionValidationError("Choose a valid daily delivery time.")
    return preferred_time


def malaysia_now() -> str:
    return datetime.now(ZoneInfo(MALAYSIA_TIMEZONE)).isoformat()


def build_unsubscribe_token() -> str:
    try:
        return secrets.token_urlsafe(32)
    except Exception as exc:
        raise SubscriberRepositoryError("Could not create a secure subscription token.") from exc


class SubscriptionService:
    def __init__(self, database_path: Path):
        self.repository = SubscriberRepository(database_path)

    def initialise(self) -> None:
        self.repository.initialise()

    @staticmethod
    def _safe_subscription(record: dict[str, Any]) -> dict[str, Any]:
        return {
            "location": record["location"],
            "preferred_time": record["preferred_time"],
            "timezone": record["timezone"],
            "is_active": bool(record["is_active"]),
            "consent_given": bool(record["consent_given"]),
        }

    def subscribe(self, *, email: str, location: str, preferred_time: str, consent_given: bool) -> tuple[dict[str, Any], str]:
        normalized_email = normalize_email(email)
        supported_location = validate_location(location)
        valid_time = validate_preferred_time(preferred_time)
        if consent_given is not True:
            raise SubscriptionValidationError("Consent is required to create a daily email subscription.")
        existing = self.repository.get_by_email_and_location(normalized_email, supported_location)
        if existing is not None and existing["is_active"]:
            raise DuplicateActiveSubscriptionError("You already have an active subscription for this location.")
        now = malaysia_now()
        if existing is not None:
            self.repository.update_preferred_time(
                unsubscribe_token=existing["unsubscribe_token"], preferred_time=valid_time, now=now
            )
            record = self.repository.reactivate(
                unsubscribe_token=existing["unsubscribe_token"], consent_timestamp=now, now=now
            )
            assert record is not None
            return self._safe_subscription(record), existing["unsubscribe_token"]
        token = build_unsubscribe_token()
        record = self.repository.add_subscriber(
            email=normalized_email,
            location=supported_location,
            preferred_time=valid_time,
            timezone=MALAYSIA_TIMEZONE,
            consent_timestamp=now,
            now=now,
            unsubscribe_token=token,
        )
        return self._safe_subscription(record), token

    def get_managed_subscription(self, token: str | None) -> dict[str, Any]:
        if not token:
            raise SubscriptionNotFoundError("No local subscription-management session is available.")
        record = self.repository.get_by_token(token)
        if record is None:
            raise SubscriptionNotFoundError("No local subscription-management session is available.")
        return self._safe_subscription(record)

    def update_location(self, *, token: str | None, location: str) -> dict[str, Any]:
        if not token:
            raise SubscriptionNotFoundError("No local subscription-management session is available.")
        record = self.repository.update_location(
            unsubscribe_token=token, location=validate_location(location), now=malaysia_now()
        )
        if record is None:
            raise SubscriptionNotFoundError("No local subscription-management session is available.")
        return self._safe_subscription(record)

    def update_preferred_time(self, *, token: str | None, preferred_time: str) -> dict[str, Any]:
        if not token:
            raise SubscriptionNotFoundError("No local subscription-management session is available.")
        record = self.repository.update_preferred_time(
            unsubscribe_token=token, preferred_time=validate_preferred_time(preferred_time), now=malaysia_now()
        )
        if record is None:
            raise SubscriptionNotFoundError("No local subscription-management session is available.")
        return self._safe_subscription(record)

    def unsubscribe(self, *, token: str | None) -> dict[str, Any]:
        if not token:
            raise SubscriptionNotFoundError("No local subscription-management session is available.")
        record = self.repository.unsubscribe(unsubscribe_token=token, now=malaysia_now())
        if record is None:
            raise SubscriptionNotFoundError("No local subscription-management session is available.")
        return self._safe_subscription(record)

    def reactivate(self, *, token: str | None, consent_given: bool) -> dict[str, Any]:
        if consent_given is not True:
            raise SubscriptionValidationError("Consent is required to reactivate a subscription.")
        if not token:
            raise SubscriptionNotFoundError("No local subscription-management session is available.")
        now = malaysia_now()
        record = self.repository.reactivate(unsubscribe_token=token, consent_timestamp=now, now=now)
        if record is None:
            raise SubscriptionNotFoundError("No local subscription-management session is available.")
        return self._safe_subscription(record)
