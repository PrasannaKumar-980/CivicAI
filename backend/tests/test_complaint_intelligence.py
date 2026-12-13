import unittest
from unittest.mock import patch

from pydantic import ValidationError

from app.schemas.ai import (
    ComplaintCategory,
    ComplaintClassificationRequest,
    ComplaintPriority,
)
from app.services.complaint_intelligence import (
    ModelClassification,
    classify_synthetic_complaint,
    validate_department_mapping,
)
from app.services.gemini_service import (
    GeminiProviderError,
    GeminiTransientProviderError,
)


VALID_MAPPING = {
    "Water Supply": "Water Resources Department",
    "Electricity": "Electricity Department",
    "Roads and Infrastructure": "Public Works Department",
    "Sanitation": "Municipal Administration",
    "Public Health": "Public Health Department",
    "Agriculture": "Agriculture Department",
    "Education": "Education Department",
    "Pensions and Welfare": "Pensions and Welfare Department",
    "Public Safety": "Public Safety Department",
    "Other": "General Public Services Department",
}


def valid_model_json(**overrides: str) -> str:
    data = {
        "category": "Water Supply",
        "priority": "MEDIUM",
        "summary": "A fictional neighborhood has no running water.",
        "confidence": 0.91,
    }
    data.update(overrides)
    import json

    return json.dumps(data)


class ComplaintIntelligenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.request = ComplaintClassificationRequest(
            complaint_text="A fictional neighborhood has no running water.",
            is_synthetic=True,
        )
        self.mapping_patch = patch(
            "app.services.complaint_intelligence.settings.AI_CATEGORY_DEPARTMENT_MAPPING",
            VALID_MAPPING,
        )
        self.mapping_patch.start()
        self.addCleanup(self.mapping_patch.stop)

    def test_valid_classification_uses_approved_department_mapping(self) -> None:
        with patch(
            "app.services.complaint_intelligence.gemini_service.generate_text",
            return_value=valid_model_json(
                summary="Unsupported claim invented by the model."
            ),
        ) as generate_text:
            result = classify_synthetic_complaint(self.request)

        self.assertEqual(result.category, ComplaintCategory.WATER_SUPPLY)
        self.assertEqual(result.recommended_department, "Water Resources Department")
        self.assertEqual(result.priority, ComplaintPriority.MEDIUM)
        self.assertEqual(result.processing_status, "model")
        self.assertEqual(result.confidence, 0.91)
        self.assertEqual(result.summary, self.request.complaint_text)
        self.assertNotIn("Unsupported claim", result.summary)
        self.assertIn("water services team", result.recommended_action)
        prompt = generate_text.call_args.args[0]
        self.assertIn(self.request.complaint_text, prompt)
        self.assertIn("Do not invent emergencies", prompt)

    def test_invalid_category_priority_and_malformed_json_use_safe_fallback(self) -> None:
        responses = (
            valid_model_json(category="Unapproved Department"),
            valid_model_json(priority="CATASTROPHIC"),
            "not valid json",
        )
        for response in responses:
            with self.subTest(response=response), patch(
                "app.services.complaint_intelligence.gemini_service.generate_text",
                return_value=response,
            ):
                result = classify_synthetic_complaint(self.request)
                self.assertEqual(result.category, ComplaintCategory.OTHER)
                self.assertEqual(
                    result.recommended_department,
                    "General Public Services Department",
                )
                self.assertEqual(result.priority, ComplaintPriority.MEDIUM)
                self.assertEqual(result.confidence, 0)
                self.assertEqual(result.processing_status, "fallback")

    def test_critical_priority_requires_explicit_evidence(self) -> None:
        with patch(
            "app.services.complaint_intelligence.gemini_service.generate_text",
            return_value=valid_model_json(priority="CRITICAL"),
        ):
            result = classify_synthetic_complaint(self.request)
        self.assertEqual(result.processing_status, "fallback")
        self.assertEqual(result.priority, ComplaintPriority.MEDIUM)

    def test_transient_provider_failure_is_retried_once(self) -> None:
        with patch(
            "app.services.complaint_intelligence.gemini_service.generate_text",
            side_effect=[
                GeminiTransientProviderError("temporary"),
                valid_model_json(),
            ],
        ) as generate_text:
            result = classify_synthetic_complaint(self.request)
        self.assertEqual(result.processing_status, "model")
        self.assertEqual(generate_text.call_count, 2)

        with patch(
            "app.services.complaint_intelligence.gemini_service.generate_text",
            side_effect=GeminiProviderError("permanent"),
        ) as generate_text:
            with self.assertRaises(GeminiProviderError):
                classify_synthetic_complaint(self.request)
        generate_text.assert_called_once()

    def test_department_mapping_requires_all_categories_and_valid_values(self) -> None:
        with self.assertRaises(ValueError):
            validate_department_mapping(
                {key: value for key, value in VALID_MAPPING.items() if key != "Other"}
            )
        invalid = {**VALID_MAPPING, "Other": " "}
        with self.assertRaises(ValueError):
            validate_department_mapping(invalid)

    def test_confidence_is_bounded_and_sensitive_input_is_rejected(self) -> None:
        for confidence in (-0.01, 1.01):
            with self.subTest(confidence=confidence), self.assertRaises(ValidationError):
                ModelClassification.model_validate_json(
                    valid_model_json(confidence=confidence)
                )

        for text in (
            "A fictional issue; contact me at citizen@example.test",
            "A fictional issue; phone 555-123-4567",
            "A fictional issue; tracking CIV-ABCDEF123456",
            "A fictional issue at 42 Sample Street",
        ):
            with self.subTest(text=text), self.assertRaises(ValidationError):
                ComplaintClassificationRequest(
                    complaint_text=text,
                    is_synthetic=True,
                )

        with self.assertRaises(ValidationError):
            ComplaintClassificationRequest(
                complaint_text=self.request.complaint_text,
                is_synthetic=False,
            )

    def test_invalid_model_output_logs_do_not_include_complaint_text(self) -> None:
        private_like_text = "fictional marker private-identifier-7391"
        request = ComplaintClassificationRequest(
            complaint_text=f"A fictional outage includes {private_like_text}.",
            is_synthetic=True,
        )
        with (
            patch(
                "app.services.complaint_intelligence.gemini_service.generate_text",
                return_value="{invalid",
            ),
            self.assertLogs("app.services.complaint_intelligence", level="WARNING") as logs,
        ):
            classify_synthetic_complaint(request)
        self.assertNotIn(private_like_text, "\n".join(logs.output))


if __name__ == "__main__":
    unittest.main()
