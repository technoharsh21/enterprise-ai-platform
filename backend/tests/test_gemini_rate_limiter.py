
from concurrent.futures import ThreadPoolExecutor

import pytest

import app.services.llm.gemini as gemini


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """Keep rate-limiter state isolated between tests."""
    with gemini._rate_limit_lock:
        gemini._request_timestamps.clear()

    yield

    with gemini._rate_limit_lock:
        gemini._request_timestamps.clear()


def test_allows_first_15_requests_without_waiting(monkeypatch):
    monkeypatch.setattr(gemini, "monotonic", lambda: 0)

    sleep_calls = []
    monkeypatch.setattr(
        gemini,
        "sleep",
        lambda seconds: sleep_calls.append(seconds),
    )

    for _ in range(15):
        gemini.wait_for_rate_limit()

    assert len(gemini._request_timestamps) == 15
    assert sleep_calls == []


def test_16th_request_waits_until_slot_is_available(monkeypatch):
    current_time = [0]
    sleep_calls = []

    monkeypatch.setattr(
        gemini,
        "monotonic",
        lambda: current_time[0],
    )

    def fake_sleep(seconds):
        sleep_calls.append(seconds)
        current_time[0] += seconds

    monkeypatch.setattr(gemini, "sleep", fake_sleep)

    for _ in range(15):
        gemini.wait_for_rate_limit()

    gemini.wait_for_rate_limit()

    assert sleep_calls == [60]
    assert len(gemini._request_timestamps) == 1
    assert gemini._request_timestamps[0] == 60


def test_expired_requests_free_up_slots(monkeypatch):
    current_time = [0]
    sleep_calls = []

    monkeypatch.setattr(
        gemini,
        "monotonic",
        lambda: current_time[0],
    )

    monkeypatch.setattr(
        gemini,
        "sleep",
        lambda seconds: sleep_calls.append(seconds),
    )

    gemini.wait_for_rate_limit()

    # Move forward by exactly 60 seconds.
    current_time[0] = 60

    gemini.wait_for_rate_limit()

    assert sleep_calls == []
    assert len(gemini._request_timestamps) == 1
    assert gemini._request_timestamps[0] == 60


def test_concurrent_requests_are_thread_safe(monkeypatch):
    monkeypatch.setattr(gemini, "monotonic", lambda: 0)

    sleep_calls = []
    monkeypatch.setattr(
        gemini,
        "sleep",
        lambda seconds: sleep_calls.append(seconds),
    )

    with ThreadPoolExecutor(max_workers=15) as executor:
        list(
            executor.map(
                lambda _: gemini.wait_for_rate_limit(),
                range(15),
            )
        )

    assert len(gemini._request_timestamps) == 15
    assert sleep_calls == []
