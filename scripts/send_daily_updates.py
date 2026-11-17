"""Send or preview daily FloodSense MY updates outside the browser dashboard."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE_DIR))

from main import SUBSCRIBER_DATABASE_PATH  # noqa: E402
from services.daily_delivery_service import DailyDeliveryService  # noqa: E402
from services.daily_prediction_service import DailyPredictionService  # noqa: E402
from services.email_service import EmailDeliveryError, EmailService  # noqa: E402
from services.subscriber_repository import SubscriberRepository, SubscriberRepositoryError  # noqa: E402
from services.subscription_service import mask_email  # noqa: E402


def load_local_environment() -> None:
    environment_file = BASE_DIR / ".env"
    if not environment_file.exists():
        return
    for line in environment_file.read_text(encoding="utf-8").splitlines():
        key, separator, value = line.strip().partition("=")
        if separator and key and not key.startswith("#"):
            os.environ.setdefault(key, value.strip().strip('"').strip("'"))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Send optional daily FloodSense MY updates.")
    parser.add_argument("--dry-run", action="store_true", help="Build previews without sending or updating delivery records.")
    parser.add_argument("--send-now", action="store_true", help="Send today's update to active subscribers immediately.")
    parser.add_argument("--test-email", help="Send one test email without changing subscriber delivery records.")
    parser.add_argument("--location", default="Kuala Lumpur", help="Supported location for --test-email mode.")
    parser.add_argument("--preview-dir", type=Path, default=BASE_DIR / "output" / "email_previews")
    return parser.parse_args()


def configure_logging() -> None:
    log_dir = BASE_DIR / "private_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(log_dir / "daily_updates.log", encoding="utf-8"), logging.StreamHandler()],
    )


def save_previews(previews: tuple[tuple[str, str, str], ...], preview_dir: Path) -> None:
    if not previews:
        return
    preview_dir.mkdir(parents=True, exist_ok=True)
    for index, (_, html_body, text_body) in enumerate(previews, start=1):
        (preview_dir / f"daily_update_preview_{index}.html").write_text(html_body, encoding="utf-8")
        (preview_dir / f"daily_update_preview_{index}.txt").write_text(text_body, encoding="utf-8")


def main() -> int:
    args = parse_args()
    load_local_environment()
    configure_logging()
    repository = SubscriberRepository(SUBSCRIBER_DATABASE_PATH)
    try:
        repository.initialise()
        delivery_service = DailyDeliveryService(repository, DailyPredictionService(), EmailService())
        summary = delivery_service.run(
            dry_run=args.dry_run, send_now=args.send_now, test_email=args.test_email, test_location=args.location
        )
        if args.dry_run:
            save_previews(summary.previews, args.preview_dir)
            logging.info("Dry run completed: considered=%s previews=%s failed=%s", summary.considered, len(summary.previews), summary.failed)
        else:
            logging.info("Daily delivery completed: considered=%s sent=%s skipped=%s failed=%s", summary.considered, summary.sent, summary.skipped, summary.failed)
        return 0 if summary.failed == 0 else 1
    except (SubscriberRepositoryError, EmailDeliveryError, ValueError) as exc:
        logging.error("Daily delivery process failed safely: %s", type(exc).__name__)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
