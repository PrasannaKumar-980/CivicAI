import logging
from functools import lru_cache

import httpx2
from google import genai
from google.genai import errors, types

from app.core.config import settings

logger = logging.getLogger(__name__)
MAX_PROMPT_CHARACTERS = 4_000
MAX_OUTPUT_TOKENS = 256


class GeminiServiceError(Exception):
    pass


class GeminiNotConfiguredError(GeminiServiceError):
    pass


class GeminiTimeoutError(GeminiServiceError):
    pass


class GeminiProviderError(GeminiServiceError):
    pass


class GeminiTransientProviderError(GeminiProviderError):
    pass


class GeminiResponseError(GeminiServiceError):
    pass


class GeminiPromptError(GeminiServiceError):
    pass


@lru_cache(maxsize=1)
def _create_client(api_key: str, timeout_ms: int) -> genai.Client:
    return genai.Client(
        api_key=api_key,
        http_options=types.HttpOptions(timeout=timeout_ms),
    )


class GeminiService:
    def __init__(self, client: genai.Client | None = None) -> None:
        self._client = client

    @staticmethod
    def is_configured() -> bool:
        return bool(settings.GEMINI_API_KEY.get_secret_value().strip())

    def _get_client(self) -> genai.Client:
        if self._client is not None:
            return self._client

        api_key = settings.GEMINI_API_KEY.get_secret_value().strip()
        if not api_key:
            raise GeminiNotConfiguredError("Gemini is not configured.")

        timeout_ms = settings.GEMINI_TIMEOUT_SECONDS * 1_000
        self._client = _create_client(api_key, timeout_ms)
        return self._client

    def generate_text(self, prompt: str) -> str:
        normalized_prompt = prompt.strip()
        if not normalized_prompt or len(normalized_prompt) > MAX_PROMPT_CHARACTERS:
            raise GeminiPromptError("Prompt must contain 1 to 4000 characters.")

        try:
            interaction = self._get_client().interactions.create(
                model=settings.GEMINI_MODEL,
                input=normalized_prompt,
                generation_config={"max_output_tokens": MAX_OUTPUT_TOKENS},
                store=False,
            )
        except (httpx2.TimeoutException, TimeoutError) as exc:
            logger.warning("Gemini request timed out (%s)", type(exc).__name__)
            raise GeminiTimeoutError("Gemini request timed out.") from None
        except errors.APIError as exc:
            if getattr(exc, "code", None) in {429, 500, 502, 503, 504}:
                logger.warning(
                    "Gemini transient request failure (status=%s)",
                    getattr(exc, "code", "unknown"),
                )
                raise GeminiTransientProviderError(
                    "Gemini request failed temporarily."
                ) from None
            logger.warning("Gemini request failed (%s)", type(exc).__name__)
            raise GeminiProviderError("Gemini request failed.") from None
        except httpx2.TransportError as exc:
            logger.warning("Gemini request failed (%s)", type(exc).__name__)
            raise GeminiProviderError("Gemini request failed.") from None

        text = getattr(interaction, "output_text", None)
        if not isinstance(text, str) or not text.strip():
            logger.warning("Gemini returned an empty or invalid text response")
            raise GeminiResponseError("Gemini returned an invalid response.")
        return text.strip()


gemini_service = GeminiService()
