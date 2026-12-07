
from functools import lru_cache

from google import genai
from google.genai import types

from app.core.config import GEMINI_API_KEY, GEMINI_MODEL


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
