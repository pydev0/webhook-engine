import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch

import pytest

from app.worker.tasks import _get_backoff_delay, _handle_failure


def test_backoff_delay_increases():
    delays = [_get_backoff_delay(i) for i in range(1, 6)]
    # Each delay should be >= the base schedule value
    assert delays[0] >= 30
    assert delays[1] >= 120
    assert delays[2] >= 480
    assert delays[3] >= 1800
    assert delays[4] >= 3600


def test_backoff_delay_capped():
    # Attempt beyond max should use the last schedule entry
    delay = _get_backoff_delay(100)
    assert delay >= 3600
    assert delay <= 3960  # 3600 + 10% jitter


def test_handle_failure_schedules_retry():
    attempt = MagicMock()
    attempt.id = uuid.uuid4()
    attempt.attempt_number = 1

    endpoint = MagicMock()
    endpoint.id = uuid.uuid4()
    endpoint.failure_count = 0
    endpoint.is_active = True

    db = MagicMock()

    with patch("app.worker.tasks.deliver_webhook") as mock_task:
        with patch("app.worker.tasks.settings") as mock_settings:
            mock_settings.MAX_RETRIES = 5
            mock_settings.CONSECUTIVE_FAILURE_THRESHOLD = 5
            _handle_failure(db, attempt, endpoint, "HTTP 500")

    assert attempt.status == "failed"
    assert attempt.attempt_number == 2
    assert endpoint.failure_count == 1
    mock_task.apply_async.assert_called_once()


def test_handle_failure_dead_letter_on_max_retries():
    attempt = MagicMock()
    attempt.id = uuid.uuid4()
    attempt.attempt_number = 5

    endpoint = MagicMock()
    endpoint.id = uuid.uuid4()
    endpoint.failure_count = 3
    endpoint.is_active = True

    db = MagicMock()

    with patch("app.worker.tasks.deliver_webhook"):
        with patch("app.worker.tasks.settings") as mock_settings:
            mock_settings.MAX_RETRIES = 5
            mock_settings.CONSECUTIVE_FAILURE_THRESHOLD = 5
            _handle_failure(db, attempt, endpoint, "HTTP 500")

    assert attempt.status == "dead_letter"


def test_handle_failure_auto_disables_endpoint():
    attempt = MagicMock()
    attempt.id = uuid.uuid4()
    attempt.attempt_number = 1

    endpoint = MagicMock()
    endpoint.id = uuid.uuid4()
    endpoint.failure_count = 4  # Will become 5
    endpoint.is_active = True

    db = MagicMock()

    with patch("app.worker.tasks.deliver_webhook"):
        with patch("app.worker.tasks.settings") as mock_settings:
            mock_settings.MAX_RETRIES = 5
            mock_settings.CONSECUTIVE_FAILURE_THRESHOLD = 5
            _handle_failure(db, attempt, endpoint, "Timeout")

    assert endpoint.is_active is False
    assert endpoint.failure_count == 5
