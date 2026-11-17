"""Independent daily delivery orchestration for active optional subscribers."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
import logging
from typing import Any
from zoneinfo import ZoneInfo

from services.daily_prediction_service import DailyPrediction, DailyPredictionError, DailyPredictionService
from services.email_service import EmailDeliveryError, EmailService
from services.location_support import SUPPORTED_LOCATIONS
from services.subscription_service import MALAYSIA_TIMEZONE, mask_email
from services.subscriber_repository import SubscriberRepository, SubscriberRepositoryError


MAX_RETRY_ATTEMPTS = 3
DELIVERY_GRACE_MINUTES = 15
PERMANENT_FAILURE_CATEGORIES = {
    "email_configuration_missing",
    "email_authentication_failed",
    "invalid_subscriber_address",
    "email_provider_rejected",
    "email_provider_delivery_uncertain",
}
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DeliverySummary:
    considered: int = 0
    sent: int = 0
    skipped: int = 0
    failed: int = 0
    previews: tuple[tuple[str, str, str], ...] = ()


def due_scheduled_date(preferred_time: str, now: datetime) -> str | None:
    """Return the due local date within the scheduler grace window, including midnight rollover."""
    local_now = now.astimezone(ZoneInfo(MALAYSIA_TIMEZONE))
    hour, minute = map(int, preferred_time.split(":"))
    for offset_days in (0, 1):
        scheduled_date = local_now.date() - timedelta(days=offset_days)
        scheduled_at = datetime(
            scheduled_date.year, scheduled_date.month, scheduled_date.day, hour, minute,
            tzinfo=ZoneInfo(MALAYSIA_TIMEZONE),
        )
        if scheduled_at <= local_now < scheduled_at + timedelta(minutes=DELIVERY_GRACE_MINUTES):
            return scheduled_date.isoformat()
    return None


class DailyDeliveryService:
    def __init__(self, repository: SubscriberRepository, prediction_service: DailyPredictionService, email_service: EmailService):
        self.repository = repository
        self.prediction_service = prediction_service
        self.email_service = email_service

    @staticmethod
    def _now(now: datetime | None) -> datetime:
        return (now or datetime.now(ZoneInfo(MALAYSIA_TIMEZONE))).astimezone(ZoneInfo(MALAYSIA_TIMEZONE))

    def _build_preview(self, subscriber: dict[str, Any], scheduled_date: str) -> tuple[str, str, str]:
        prediction = self.prediction_service.predict_for_location(subscriber["location"], datetime.fromisoformat(scheduled_date).date())
        return self.email_service.render(prediction, subscriber["unsubscribe_token"])

    def run(
        self,
        *,
        now: datetime | None = None,
        dry_run: bool = False,
        send_now: bool = False,
        test_email: str | None = None,
        test_location: str = "Kuala Lumpur",
    ) -> DeliverySummary:
        local_now = self._now(now)
        timestamp = local_now.isoformat()
        previews: list[tuple[str, str, str]] = []
        considered = sent = skipped = failed = 0

        if test_email:
            if test_location not in SUPPORTED_LOCATIONS:
                raise ValueError("Unsupported test location.")
            synthetic_subscriber = {
                "location": test_location,
                "unsubscribe_token": "test-mode-token-not-a-subscriber-token",
                "email": test_email,
            }
            subject, html_body, text_body = self._build_preview(synthetic_subscriber, local_now.date().isoformat())
            if dry_run:
                return DeliverySummary(considered=1, previews=((subject, html_body, text_body),))
            self.email_service.send(recipient=test_email, subject=subject, html_body=html_body, text_body=text_body)
            return DeliverySummary(considered=1, sent=1)

        for subscriber in self.repository.get_active_subscribers():
            considered += 1
            delivery: dict[str, Any] | None = None
            if subscriber["location"] not in SUPPORTED_LOCATIONS:
                skipped += 1
                continue
            scheduled_date = local_now.date().isoformat() if send_now else due_scheduled_date(subscriber["preferred_time"], local_now)
            if scheduled_date is None:
                skipped += 1
                continue
            if dry_run:
                try:
                    previews.append(self._build_preview(subscriber, scheduled_date))
                except DailyPredictionError:
                    failed += 1
                continue
            try:
                existing = self.repository.get_delivery(
                    subscriber_id=int(subscriber["subscriber_id"]), scheduled_local_date=scheduled_date
                )
                if existing and (
                    existing["delivery_status"] == "success"
                    or existing["error_category"] in PERMANENT_FAILURE_CATEGORIES
                ):
                    skipped += 1
                    continue
                delivery = self.repository.begin_delivery_attempt(
                    subscriber_id=int(subscriber["subscriber_id"]),
                    scheduled_local_date=scheduled_date,
                    attempted_at=timestamp,
                    max_retries=MAX_RETRY_ATTEMPTS,
                )
                if delivery is None:
                    skipped += 1
                    continue
                subject, html_body, text_body = self._build_preview(subscriber, scheduled_date)
                provider_message_id = self.email_service.send(
                    recipient=subscriber["email"], subject=subject, html_body=html_body, text_body=text_body
                )
                self.repository.complete_delivery_success(
                    delivery_id=int(delivery["delivery_id"]),
                    provider_message_id=provider_message_id,
                    delivered_at=timestamp,
                    unsubscribe_token=subscriber["unsubscribe_token"],
                )
                logger.info(
                    "daily_delivery subscriber=%s location=%s status=success retry=%s provider_message_id=%s",
                    mask_email(subscriber["email"]), subscriber["location"], delivery["retry_count"], provider_message_id,
                )
                sent += 1
            except DailyPredictionError as exc:
                self._record_failure(delivery, subscriber, str(exc), timestamp)
                logger.warning(
                    "daily_delivery subscriber=%s location=%s status=failed category=%s",
                    mask_email(subscriber["email"]), subscriber["location"], str(exc),
                )
                failed += 1
            except EmailDeliveryError as exc:
                self._record_failure(delivery, subscriber, exc.category, timestamp)
                logger.warning(
                    "daily_delivery subscriber=%s location=%s status=failed category=%s retry=%s",
                    mask_email(subscriber["email"]), subscriber["location"], exc.category,
                    delivery["retry_count"] if delivery else 0,
                )
                failed += 1
            except SubscriberRepositoryError:
                failed += 1
        return DeliverySummary(considered=considered, sent=sent, skipped=skipped, failed=failed, previews=tuple(previews))

    def _record_failure(
        self,
        delivery: dict[str, Any] | None,
        subscriber: dict[str, Any],
        category: str,
        timestamp: str,
    ) -> None:
        if delivery is None:
            return
        try:
            self.repository.complete_delivery_failure(
                delivery_id=int(delivery["delivery_id"]),
                error_category=category,
                failed_at=timestamp,
                unsubscribe_token=subscriber["unsubscribe_token"],
            )
        except SubscriberRepositoryError:
            return
