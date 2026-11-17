from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from services.subscriber_repository import DuplicateActiveSubscriptionError, SubscriberRepositoryError
from services.subscription_service import (
    SubscriptionService,
    SubscriptionValidationError,
    build_unsubscribe_token,
)


class SubscriptionServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temporary_directory.name) / "subscribers.sqlite3"
        self.service = SubscriptionService(self.database_path)
        self.service.initialise()

    def tearDown(self) -> None:
        self.temporary_directory.cleanup()

    def subscribe(self, **overrides):
        payload = {
            "email": "  Flood.User+fyp@Example.COM  ",
            "location": "Kajang",
            "preferred_time": "08:00",
            "consent_given": True,
        }
        payload.update(overrides)
        return self.service.subscribe(**payload)

    def test_database_initialisation_creates_schema(self) -> None:
        self.assertTrue(self.database_path.exists())
        with sqlite3.connect(self.database_path) as connection:
            columns = {row[1] for row in connection.execute("PRAGMA table_info(subscribers)")}
        self.assertTrue({"email", "location", "unsubscribe_token", "consent_timestamp"}.issubset(columns))

    def test_valid_subscription_normalises_email_and_returns_safe_data(self) -> None:
        subscription, token = self.subscribe()
        self.assertEqual(subscription["location"], "Kajang")
        self.assertTrue(subscription["is_active"])
        self.assertNotIn("email", subscription)
        self.assertGreaterEqual(len(token), 40)

    def test_invalid_email_is_rejected(self) -> None:
        with self.assertRaises(SubscriptionValidationError):
            self.subscribe(email="not an email")

    def test_missing_consent_is_rejected(self) -> None:
        with self.assertRaises(SubscriptionValidationError):
            self.subscribe(consent_given=False)

    def test_unsupported_location_is_rejected(self) -> None:
        with self.assertRaises(SubscriptionValidationError):
            self.subscribe(location="Penang")

    def test_duplicate_active_subscription_is_prevented(self) -> None:
        self.subscribe()
        with self.assertRaises(DuplicateActiveSubscriptionError):
            self.subscribe()

    def test_multiple_supported_locations_are_intentionally_allowed(self) -> None:
        self.subscribe(location="Kajang")
        subscription, _ = self.subscribe(location="Klang")
        self.assertEqual(subscription["location"], "Klang")

    def test_preferred_location_and_time_can_be_updated(self) -> None:
        _, token = self.subscribe()
        updated_location = self.service.update_location(token=token, location="Kuala Lumpur")
        updated_time = self.service.update_preferred_time(token=token, preferred_time="18:30")
        self.assertEqual(updated_location["location"], "Kuala Lumpur")
        self.assertEqual(updated_time["preferred_time"], "18:30")

    def test_unsubscribe_and_reactivate(self) -> None:
        _, token = self.subscribe()
        inactive = self.service.unsubscribe(token=token)
        self.assertFalse(inactive["is_active"])
        active = self.service.reactivate(token=token, consent_given=True)
        self.assertTrue(active["is_active"])

    def test_secure_tokens_are_unique_and_do_not_contain_email(self) -> None:
        first, second = build_unsubscribe_token(), build_unsubscribe_token()
        self.assertNotEqual(first, second)
        self.assertNotIn("@", first)
        self.assertGreaterEqual(len(first), 40)

    def test_future_delivery_status_can_be_recorded(self) -> None:
        _, token = self.subscribe()
        self.service.repository.record_delivery_success(
            unsubscribe_token=token, delivered_at="2026-08-06T08:00:00+08:00"
        )
        self.service.repository.record_delivery_failure(
            unsubscribe_token=token, status="smtp_unavailable", now="2026-08-06T08:05:00+08:00"
        )
        record = self.service.repository.get_by_token(token)
        self.assertEqual(record["last_email_status"], "smtp_unavailable")
        self.assertIsNotNone(record["last_successful_email_at"])

    def test_database_failure_is_wrapped(self) -> None:
        unavailable = SubscriptionService(Path("/dev/null") / "subscribers.sqlite3")
        with self.assertRaises(SubscriberRepositoryError):
            unavailable.initialise()

    def test_exact_browser_coordinates_are_not_stored(self) -> None:
        self.subscribe()
        with sqlite3.connect(self.database_path) as connection:
            columns = {row[1] for row in connection.execute("PRAGMA table_info(subscribers)")}
        self.assertNotIn("latitude", columns)
        self.assertNotIn("longitude", columns)


if __name__ == "__main__":
    unittest.main()
