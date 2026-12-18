
from collections import deque
from functools import lru_cache
from threading import Lock
from time import monotonic, sleep

from google import genai
from google.genai import types

from app.core.config import GEMINI_API_KEY, GEMINI_MODEL


# Gemini API rate limit
REQUESTS_PER_MINUTE = 15
RATE_LIMIT_WINDOW_SECONDS = 60

_request_timestamps = deque()
_rate_limit_lock = Lock()


def wait_for_rate_limit():
    """
    Enforce a maximum of 15 Gemini requests in any rolling
    60-second window.

    Thread-safe for concurrent requests within one process.
    """
    while True:
        with _rate_limit_lock:
            current_time = monotonic()

            # Remove timestamps older than the 60-second window.
            while (
                _request_timestamps
                and current_time - _request_timestamps[0]
                >= RATE_LIMIT_WINDOW_SECONDS
            ):
                _request_timestamps.popleft()

            # Reserve a slot if the limit has not been reached.
            if len(_request_timestamps) < REQUESTS_PER_MINUTE:
                _request_timestamps.append(current_time)
                return

            # Calculate when the oldest request expires.
            wait_seconds = (
                RATE_LIMIT_WINDOW_SECONDS
                - (current_time - _request_timestamps[0])
            )

        # Sleep outside the lock so other threads can proceed.
        sleep(max(wait_seconds, 0))


@lru_cache(maxsize=1)
def get_gemini_client() -> genai.Client:
    """Create and reuse a Gemini API client."""

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is not configured"
        )

    return genai.Client(api_key=GEMINI_API_KEY)


def generate_text(
    prompt: str,
    system_instruction: str | None = None,
    temperature: float = 0.2,
    max_output_tokens: int = 1024,
) -> str:
    """Generate text using the configured Gemini model."""

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty")

    if not 0 <= temperature <= 2:
        raise ValueError("Temperature must be between 0 and 2")

    if max_output_tokens <= 0:
        raise ValueError(
            "max_output_tokens must be greater than zero"
        )

    client = get_gemini_client()

    config = types.GenerateContentConfig(
        system_instruction=system_instruction,
        temperature=temperature,
        max_output_tokens=max_output_tokens,
    )

    # Wait until a request slot is available.
    wait_for_rate_limit()

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt,
        config=config,
    )

    if not response.text:
        raise RuntimeError(
            "Gemini returned an empty response"
        )

    return response.text.strip()
