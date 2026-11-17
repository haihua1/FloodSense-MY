from __future__ import annotations

import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from services.daily_delivery_service import DailyDeliveryService, due_scheduled_date
from services.daily_prediction_service import DailyPrediction, DailyPredictionError, DailyPredictionService
from services.email_service import EmailDeliveryError, EmailService, REQUIRED_DISCLAIMER
from services.subscriber_repository import SubscriberRepository
from services.subscription_service import SubscriptionService


class FakePredictionService:
    def __init__(self, failure: str | None = None):
        self.failure = failure

    def predict_for_location(self, location, local_date):
        if self.failure:
            raise DailyPredictionError(self.failure)
        return DailyPrediction(
            location=location, local_date=local_date.isoformat(), risk_label="Low Risk", risk_level="low",
            probability_percent=12.5, weather_timestamp="2026-08-06 08:00", weather_source="Open-Meteo forecast API",
            weather_summary="Forecast peak rainfall is 0.0 mm/hour; temperature 27.0°C.", rainfall_3h=0.0,
            rainfall_6h=0.0, rainfall_24h=0.0, temperature_c=27.0, humidity_percent=75.0,
            wind_speed_kmh=5.0, explanation="The prediction is based on combined weather variables.",
        )


class FakeEmailService:
    def __init__(self, failure: EmailDeliveryError | None = None):
        self.failure = failure
        self.sent = []

    def render(self, prediction, unsubscribe_token):
        return "Subject", "<p>preview</p>", "preview"

    def send(self, *, recipient, subject, html_body, text_body):
        if self.failure:
            raise self.failure
        self.sent.append((recipient, subject))
        return "provider-message-id"


class DailyDeliveryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database_path = Path(self.temp_dir.name) / "subscribers.sqlite3"
        self.subscription_service = SubscriptionService(self.database_path)
        self.subscription_service.initialise()
        _, self.token = self.subscription_service.subscribe(
            email="daily@example.test", location="Kajang", preferred_time="08:00", consent_given=True
        )
        self.repository = SubscriberRepository(self.database_path)
        self.now = datetime(2026, 8, 6, 8, 5, tzinfo=ZoneInfo("Asia/Kuala_Lumpur"))

    def tearDown(self):
        self.temp_dir.cleanup()

    def service(self, prediction=None, email=None):
        return DailyDeliveryService(
            self.repository, prediction or FakePredictionService(), email or FakeEmailService()
        )

    def test_preferred_time_and_malaysia_timezone_window(self):
        self.assertEqual(due_scheduled_date("08:00", self.now), "2026-08-06")
        self.assertIsNone(due_scheduled_date("08:00", self.now.replace(hour=9)))

    def test_successful_delivery_and_duplicate_daily_send_prevention(self):
        email = FakeEmailService()
        first = self.service(email=email).run(now=self.now)
        second = self.service(email=email).run(now=self.now)
        self.assertEqual(first.sent, 1)
        self.assertEqual(second.sent, 0)
        self.assertEqual(len(email.sent), 1)
        subscriber = self.repository.get_by_token(self.token)
        delivery = self.repository.get_delivery(subscriber_id=subscriber["subscriber_id"], scheduled_local_date="2026-08-06")
        self.assertEqual(delivery["delivery_status"], "success")
        self.assertEqual(delivery["provider_message_id"], "provider-message-id")

    def test_weather_failure_is_recorded_without_sending(self):
        email = FakeEmailService()
        summary = self.service(prediction=FakePredictionService("weather_data_unavailable"), email=email).run(now=self.now)
        self.assertEqual(summary.failed, 1)
        self.assertEqual(email.sent, [])

    def test_missing_model_feature_category_is_recorded_without_sending(self):
        summary = self.service(prediction=FakePredictionService("model_input_incomplete")).run(now=self.now)
        self.assertEqual(summary.failed, 1)

    def test_model_loading_failure_is_categorised(self):
        service = DailyPredictionService(model_path=Path(self.temp_dir.name) / "missing-model.joblib")
        with self.assertRaisesRegex(DailyPredictionError, "model_loading_failed"):
            service.predict_for_location("Kajang", self.now.date())

    def test_temporary_provider_failure_retries_up_to_limit(self):
        failing_email = FakeEmailService(EmailDeliveryError("email_provider_temporarily_unavailable", retryable=True))
        for _ in range(4):
            self.service(email=failing_email).run(now=self.now)
        subscriber = self.repository.get_by_token(self.token)
        delivery = self.repository.get_delivery(subscriber_id=subscriber["subscriber_id"], scheduled_local_date="2026-08-06")
        self.assertEqual(delivery["retry_count"], 3)
        self.assertEqual(delivery["delivery_status"], "failed")

    def test_permanent_provider_failure_is_not_retried(self):
        failing_email = FakeEmailService(EmailDeliveryError("invalid_subscriber_address", retryable=False))
        self.service(email=failing_email).run(now=self.now)
        second = self.service(email=failing_email).run(now=self.now)
        self.assertEqual(second.skipped, 1)

    def test_dry_run_creates_preview_without_delivery_log(self):
        summary = self.service().run(now=self.now, dry_run=True)
        self.assertEqual(len(summary.previews), 1)
        subscriber = self.repository.get_by_token(self.token)
        self.assertIsNone(self.repository.get_delivery(subscriber_id=subscriber["subscriber_id"], scheduled_local_date="2026-08-06"))

    def test_test_email_mode_does_not_create_delivery_record(self):
        email = FakeEmailService()
        summary = self.service(email=email).run(now=self.now, test_email="test@example.test", test_location="Klang")
        self.assertEqual(summary.sent, 1)
        self.assertEqual(len(email.sent), 1)
        subscriber = self.repository.get_by_token(self.token)
        self.assertIsNone(self.repository.get_delivery(subscriber_id=subscriber["subscriber_id"], scheduled_local_date="2026-08-06"))

    def test_unsubscribed_subscriber_is_not_eligible(self):
        self.subscription_service.unsubscribe(token=self.token)
        summary = self.service().run(now=self.now)
        self.assertEqual(summary.considered, 0)
        self.assertEqual(summary.sent, 0)

    def test_templates_include_disclaimer_and_secure_token_url(self):
        prediction = FakePredictionService().predict_for_location("Kajang", self.now.date())
        service = EmailService({"APPLICATION_BASE_URL": "https://example.test"})
        subject, html_body, text_body = service.render(prediction, "secure-token-value")
        self.assertIn("Kajang", subject)
        self.assertIn(REQUIRED_DISCLAIMER, html_body)
        self.assertIn(REQUIRED_DISCLAIMER, text_body)
        self.assertIn("unsubscribe?token=secure-token-value", html_body)
        self.assertNotIn("daily@example.test", html_body)

    def test_placeholder_unsubscribe_domain_is_not_sent(self):
        prediction = FakePredictionService().predict_for_location("Kajang", self.now.date())
        _, html_body, text_body = EmailService({"APPLICATION_BASE_URL": "https://your-domain.example"}).render(prediction, "token")
        self.assertNotIn("your-domain.example", html_body)
        self.assertIn("open the FloodSense MY dashboard", text_body)


if __name__ == "__main__":
    unittest.main()
