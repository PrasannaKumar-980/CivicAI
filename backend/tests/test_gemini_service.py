import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

import httpx2
from google.genai import errors
from pydantic import SecretStr

from app.core.config import settings
from app.services.gemini_service import (
    GeminiNotConfiguredError,
    GeminiPromptError,
    GeminiProviderError,
    GeminiResponseError,
    GeminiService,
    GeminiTransientProviderError,
    GeminiTimeoutError,
)


class GeminiServiceTests(unittest.TestCase):
    def test_text_generation_uses_stateless_bounded_sample_call(self) -> None:
        client = Mock()
        client.interactions.create.return_value = SimpleNamespace(
            output_text=" A short, safe sample response. "
        )
        service = GeminiService(client=client)

        result = service.generate_text("  Explain a public library briefly.  ")

        self.assertEqual(result, "A short, safe sample response.")
        client.interactions.create.assert_called_once_with(
            model=settings.GEMINI_MODEL,
            input="Explain a public library briefly.",
            generation_config={"max_output_tokens": 256},
            store=False,
        )

    def test_missing_key_and_invalid_prompts_fail_without_client_calls(self) -> None:
        with patch.object(settings, "GEMINI_API_KEY", SecretStr("")):
            with self.assertRaises(GeminiNotConfiguredError):
                GeminiService().generate_text("A harmless sample prompt.")

        client = Mock()
        service = GeminiService(client=client)
        with self.assertRaises(GeminiPromptError):
            service.generate_text("  ")
        with self.assertRaises(GeminiPromptError):
            service.generate_text("x" * 4_001)
        client.interactions.create.assert_not_called()

    def test_client_uses_secret_key_and_configured_timeout(self) -> None:
        fake_client = Mock()
        with (
            patch.object(settings, "GEMINI_API_KEY", SecretStr("test-only-key")),
            patch.object(settings, "GEMINI_TIMEOUT_SECONDS", 7),
            patch(
                "app.services.gemini_service._create_client",
                return_value=fake_client,
            ) as create_client,
        ):
            service = GeminiService()
            self.assertIs(service._get_client(), fake_client)
            create_client.assert_called_once_with("test-only-key", 7_000)

    def test_timeout_and_provider_errors_are_normalized_without_sensitive_logs(self) -> None:
        prompt = "non-sensitive sample only"
        secret_like_text = "sample-private-value"

        timeout_client = Mock()
        timeout_client.interactions.create.side_effect = httpx2.ReadTimeout(
            secret_like_text
        )
        with self.assertLogs("app.services.gemini_service", level="WARNING") as logs:
            with self.assertRaises(GeminiTimeoutError):
                GeminiService(client=timeout_client).generate_text(prompt)
        self.assertNotIn(secret_like_text, "\n".join(logs.output))
        self.assertNotIn(prompt, "\n".join(logs.output))

        error_client = Mock()
        error_client.interactions.create.side_effect = errors.APIError(
            503, {"message": secret_like_text}
        )
        with self.assertLogs("app.services.gemini_service", level="WARNING") as logs:
            with self.assertRaises(GeminiProviderError):
                GeminiService(client=error_client).generate_text(prompt)
        self.assertNotIn(secret_like_text, "\n".join(logs.output))

    def test_empty_model_response_is_rejected(self) -> None:
        client = Mock()
        client.interactions.create.return_value = SimpleNamespace(output_text=" ")
        with self.assertRaises(GeminiResponseError):
            GeminiService(client=client).generate_text("A harmless sample prompt.")

    def test_only_transient_api_statuses_are_marked_retryable(self) -> None:
        transient_client = Mock()
        transient_client.interactions.create.side_effect = errors.APIError(
            503, {"message": "private provider detail"}
        )
        with self.assertRaises(GeminiTransientProviderError):
            GeminiService(client=transient_client).generate_text("synthetic sample")

        permanent_client = Mock()
        permanent_client.interactions.create.side_effect = errors.APIError(
            400, {"message": "private provider detail"}
        )
        with self.assertRaises(GeminiProviderError) as raised:
            GeminiService(client=permanent_client).generate_text("synthetic sample")
        self.assertNotIsInstance(raised.exception, GeminiTransientProviderError)


if __name__ == "__main__":
    unittest.main()
