import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import app
from app.models import (
    Complaint,
    Department,
    GovernmentScheme,
    GovernmentService,
    SchemeApplication,
    SchemeApplicationDocument,
    ServiceRequest,
    ServiceRequestHistory,
    User,
)
from app.services.gemini_service import GeminiProviderError


class GovernmentIntelligenceApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite+pysqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(
            bind=self.engine, autoflush=False, autocommit=False
        )
        self.previous_overrides = app.dependency_overrides.copy()

        def override_get_db():
            with self.session_factory() as db:
                yield db

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        self.now = datetime(2026, 7, 14, 12, tzinfo=timezone.utc)
        with self.session_factory() as db:
            self.department = Department(
                department_name="Synthetic Water Department",
                description="Synthetic analytics department.",
                is_active=True,
            )
            self.other_department = Department(
                department_name="Synthetic Records Department",
                description="Another analytics department.",
                is_active=True,
            )
            db.add_all([self.department, self.other_department])
            db.flush()
            self.citizen = self._add_user(
                db, "citizen", "citizen-analytics@example.test"
            )
            self.officer = self._add_user(
                db, "officer", "officer-analytics@example.test", self.department.id
            )
            self.admin = self._add_user(
                db, "admin", "admin-analytics@example.test"
            )
            self.scheme = GovernmentScheme(
                name="Synthetic Housing Support",
                category="Housing",
                description="Synthetic scheme description.",
                eligibility_criteria="Synthetic criteria.",
                required_documents=["Synthetic proof"],
                eligibility_rules={},
                application_procedure="Synthetic application procedure.",
                source_url="https://example.test/scheme",
                is_active=True,
            )
            self.service = GovernmentService(
                department_id=self.department.id,
                name="Synthetic Water Connection",
                category="Utilities",
                description="Synthetic service description.",
                eligibility_information="Synthetic service eligibility.",
                required_documents=[],
                application_procedure="Synthetic service instructions.",
                source_url="https://example.test/service",
                is_active=True,
            )
            db.add_all([self.scheme, self.service])
            db.commit()
            for record in (
                self.department,
                self.other_department,
                self.citizen,
                self.officer,
                self.admin,
                self.scheme,
                self.service,
            ):
                db.refresh(record)
            self.department_id = self.department.id
            self.other_department_id = self.other_department.id
            self.citizen_id = self.citizen.id
            self.officer_id = self.officer.id
            self.admin_id = self.admin.id
            self.scheme_id = self.scheme.id
            self.service_id = self.service.id

        self.citizen_headers = self._headers(self.citizen_id, "citizen")
        self.officer_headers = self._headers(self.officer_id, "officer")
        self.admin_headers = self._headers(self.admin_id, "admin")

    def tearDown(self) -> None:
        self.client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous_overrides)
        self.engine.dispose()

    @staticmethod
    def _add_user(db, role: str, email: str, department_id: int | None = None):
        user = User(
            name=f"Synthetic {role.title()}",
            email=email,
            password_hash="test-hash",
            role=role,
            department_id=department_id,
        )
        db.add(user)
        db.flush()
        return user

    @staticmethod
    def _headers(user_id: int, role: str) -> dict[str, str]:
        token = create_access_token(user_id, role)
        return {"Authorization": f"Bearer {token}"}

    def _add_complaint(
        self,
        db,
        *,
        status: str,
        created_at: datetime,
        department_id: int | None = None,
        category: str = "water_supply",
        title: str = "Synthetic complaint title",
        description: str = "Synthetic complaint description.",
    ) -> Complaint:
        complaint = Complaint(
            user_id=self.citizen_id,
            department_id=department_id,
            title=title,
            description=description,
            category=category,
            priority="medium",
            status=status,
            created_at=created_at,
        )
        db.add(complaint)
        db.flush()
        return complaint

    def _add_application(
        self,
        db,
        *,
        status: str,
        submitted_at: datetime,
        officer_id: int | None = None,
    ) -> SchemeApplication:
        application = SchemeApplication(
            citizen_user_id=self.citizen_id,
            scheme_id=self.scheme_id,
            assigned_officer_id=officer_id,
            status=status,
            submitted_at=submitted_at,
        )
        db.add(application)
        db.flush()
        return application

    def _add_request(
        self,
        db,
        *,
        status: str,
        submitted_at: datetime,
        due_at: datetime | None = None,
        officer_id: int | None = None,
        reference_number: str | None = None,
        request_details: str = "Synthetic request details.",
    ) -> ServiceRequest:
        request = ServiceRequest(
            citizen_user_id=self.citizen_id,
            service_id=self.service_id,
            department_id=self.department_id,
            assigned_officer_id=officer_id,
            status=status,
            request_details=request_details,
            required_documents=[],
            submitted_at=submitted_at,
            due_at=due_at,
            reference_number=reference_number
            or f"SRQ-SYNTHETIC-{status}-{int(submitted_at.timestamp())}",
        )
        db.add(request)
        db.flush()
        return request

    def _seed_operational_records(self) -> None:
        with self.session_factory() as db:
            self._add_complaint(
                db,
                status="pending",
                created_at=self.now - timedelta(days=2),
                department_id=self.department_id,
            )
            self._add_complaint(
                db,
                status="resolved",
                created_at=self.now - timedelta(days=1),
                department_id=self.department_id,
                category="roads",
            )
            application = self._add_application(
                db,
                status="UNDER_REVIEW",
                submitted_at=self.now - timedelta(days=4),
                officer_id=self.officer_id,
            )
            db.add(
                SchemeApplicationDocument(
                    application_id=application.id,
                    uploaded_by_user_id=self.citizen_id,
                    storage_key="synthetic-document-key",
                    document_type="proof",
                    file_extension=".pdf",
                    mime_type="application/pdf",
                    size_bytes=128,
                    status="VERIFIED",
                    security_scan_status="NOT_CONFIGURED",
                )
            )
            pending = self._add_request(
                db,
                status="UNDER_REVIEW",
                submitted_at=self.now - timedelta(days=3),
                due_at=self.now - timedelta(hours=1),
                officer_id=self.officer_id,
            )
            self._add_request(
                db,
                status="SUBMITTED",
                submitted_at=self.now - timedelta(days=4),
                officer_id=None,
            )
            completed = self._add_request(
                db,
                status="COMPLETED",
                submitted_at=self.now - timedelta(days=5),
                due_at=self.now - timedelta(days=1),
                officer_id=self.officer_id,
            )
            no_history_completed = self._add_request(
                db,
                status="COMPLETED",
                submitted_at=self.now - timedelta(days=6),
                due_at=self.now - timedelta(days=2),
                officer_id=self.officer_id,
            )
            future_completed = self._add_request(
                db,
                status="COMPLETED",
                submitted_at=self.now - timedelta(days=6),
                due_at=self.now - timedelta(days=2),
                officer_id=self.officer_id,
                reference_number="SRQ-SYNTHETIC-FUTURE-COMPLETED",
            )
            db.add(
                ServiceRequestHistory(
                    service_request_id=completed.id,
                    changed_by_user_id=self.officer_id,
                    event_type="status_updated",
                    from_status="IN_PROGRESS",
                    to_status="COMPLETED",
                    created_at=self.now - timedelta(days=3),
                )
            )
            db.add(
                ServiceRequestHistory(
                    service_request_id=pending.id,
                    changed_by_user_id=self.officer_id,
                    event_type="status_updated",
                    from_status="SUBMITTED",
                    to_status="UNDER_REVIEW",
                    created_at=self.now - timedelta(days=2),
                )
            )
            db.add(
                ServiceRequestHistory(
                    service_request_id=future_completed.id,
                    changed_by_user_id=self.officer_id,
                    event_type="status_updated",
                    from_status="IN_PROGRESS",
                    to_status="COMPLETED",
                    created_at=datetime.now(timezone.utc) + timedelta(days=1),
                )
            )
            self.assertIsNotNone(no_history_completed.id)
            db.commit()

    def test_aggregate_endpoints_filter_and_exclude_personal_records(self) -> None:
        self._seed_operational_records()
        params = {
            "date_from": "2026-07-01",
            "date_to": "2026-07-31",
            "granularity": "monthly",
        }
        overview = self.client.get(
            "/api/v1/admin/intelligence/overview",
            headers=self.admin_headers,
            params=params,
        )
        self.assertEqual(overview.status_code, 200, overview.text)
        self.assertEqual(
            overview.json(),
            {
                "complaints": 2,
                "scheme_applications": 1,
                "service_requests": 5,
                "pending_workload": 4,
                "departments_reporting": 1,
            },
        )

        complaint_result = self.client.get(
            "/api/v1/admin/intelligence/complaints",
            headers=self.admin_headers,
            params=params,
        )
        self.assertEqual(complaint_result.status_code, 200, complaint_result.text)
        self.assertEqual(complaint_result.json()["total"], 2)
        self.assertEqual(complaint_result.json()["pending"], 1)
        self.assertEqual(complaint_result.json()["resolved"], 1)
        self.assertEqual(complaint_result.json()["trends"][0]["count"], 2)

        scheme_result = self.client.get(
            "/api/v1/admin/intelligence/schemes",
            headers=self.admin_headers,
            params=params,
        )
        self.assertEqual(scheme_result.status_code, 200, scheme_result.text)
        self.assertEqual(scheme_result.json()["total"], 1)
        self.assertEqual(scheme_result.json()["pending"], 1)
        self.assertEqual(
            scheme_result.json()["document_statuses"],
            [{"name": "VERIFIED", "count": 1}],
        )

        request_result = self.client.get(
            "/api/v1/admin/intelligence/service-requests",
            headers=self.admin_headers,
            params=params,
        )
        self.assertEqual(request_result.status_code, 200, request_result.text)
        self.assertEqual(request_result.json()["total"], 5)
        self.assertEqual(request_result.json()["pending"], 2)
        self.assertEqual(request_result.json()["completed"], 3)
        self.assertEqual(request_result.json()["overdue"], 1)
        self.assertEqual(request_result.json()["average_processing_days"], 2.0)
        self.assertEqual(request_result.json()["processing_samples"], 1)
        self.assertNotIn("Synthetic request details", request_result.text)
        self.assertNotIn("citizen-analytics@example.test", request_result.text)

        department_result = self.client.get(
            "/api/v1/admin/intelligence/departments",
            headers=self.admin_headers,
            params=params,
        )
        self.assertEqual(department_result.status_code, 200, department_result.text)
        water_metrics = next(
            item
            for item in department_result.json()["departments"]
            if item["department_id"] == self.department_id
        )
        self.assertEqual(water_metrics["complaints"], 2)
        self.assertEqual(water_metrics["scheme_applications"], 1)
        self.assertEqual(water_metrics["service_requests"], 5)
        self.assertEqual(water_metrics["total_workload"], 8)
        self.assertEqual(water_metrics["pending_requests"], 2)
        self.assertEqual(water_metrics["completion_rate"], 60.0)
        self.assertEqual(water_metrics["overdue_requests"], 1)
        self.assertEqual(department_result.json()["officer_total"], 1)
        self.assertEqual(len(department_result.json()["performance_trends"]), 1)

    def test_status_department_date_and_pagination_filters_are_validated(self) -> None:
        self._seed_operational_records()
        filtered = self.client.get(
            "/api/v1/admin/intelligence/service-requests",
            headers=self.admin_headers,
            params={
                "department_id": self.department_id,
                "status": "COMPLETED",
                "date_from": "2026-07-09",
                "date_to": "2026-07-14",
            },
        )
        self.assertEqual(filtered.status_code, 200, filtered.text)
        self.assertEqual(filtered.json()["total"], 1)
        self.assertEqual(filtered.json()["pending"], 0)

        filtered_scheme = self.client.get(
            "/api/v1/admin/intelligence/schemes",
            headers=self.admin_headers,
            params={
                "department_id": self.department_id,
                "status": "UNDER_REVIEW",
            },
        )
        self.assertEqual(filtered_scheme.status_code, 200, filtered_scheme.text)
        self.assertEqual(filtered_scheme.json()["total"], 1)

        filtered_departments = self.client.get(
            "/api/v1/admin/intelligence/departments",
            headers=self.admin_headers,
            params={"department_id": self.department_id},
        )
        self.assertEqual(
            filtered_departments.status_code, 200, filtered_departments.text
        )
        self.assertEqual(filtered_departments.json()["officer_total"], 1)

        zero_results = self.client.get(
            "/api/v1/admin/intelligence/service-requests",
            headers=self.admin_headers,
            params={"status": "APPROVED"},
        )
        self.assertEqual(zero_results.status_code, 200, zero_results.text)
        self.assertEqual(zero_results.json()["total"], 0)

        invalid_range = self.client.get(
            "/api/v1/admin/intelligence/overview",
            headers=self.admin_headers,
            params={"date_from": "2026-07-15", "date_to": "2026-07-01"},
        )
        self.assertEqual(invalid_range.status_code, 422)
        invalid_status = self.client.get(
            "/api/v1/admin/intelligence/overview",
            headers=self.admin_headers,
            params={"status": "UNRECOGNIZED"},
        )
        self.assertEqual(invalid_status.status_code, 422)
        unknown_department = self.client.get(
            "/api/v1/admin/intelligence/overview",
            headers=self.admin_headers,
            params={"department_id": 99999},
        )
        self.assertEqual(unknown_department.status_code, 422)
        excessive_daily_range = self.client.get(
            "/api/v1/admin/intelligence/trends",
            headers=self.admin_headers,
            params={
                "granularity": "daily",
                "date_from": "2024-01-01",
                "date_to": "2026-07-14",
            },
        )
        self.assertEqual(excessive_daily_range.status_code, 422)
        excessive_limit = self.client.get(
            "/api/v1/admin/intelligence/departments",
            headers=self.admin_headers,
            params={"limit": 101},
        )
        self.assertEqual(excessive_limit.status_code, 422)

    def test_cross_department_endpoints_require_administrator(self) -> None:
        self._seed_operational_records()
        for path in (
            "/overview",
            "/complaints",
            "/schemes",
            "/service-requests",
            "/departments",
            "/trends",
            "/ai-insights",
            "/reports",
        ):
            with self.subTest(path=path):
                citizen = self.client.get(
                    f"/api/v1/admin/intelligence{path}",
                    headers=self.citizen_headers,
                )
                officer = self.client.get(
                    f"/api/v1/admin/intelligence{path}",
                    headers=self.officer_headers,
                )
                anonymous = self.client.get(f"/api/v1/admin/intelligence{path}")
                self.assertEqual(citizen.status_code, 403)
                self.assertEqual(officer.status_code, 403)
                self.assertEqual(anonymous.status_code, 401)
        invalid_department = self.client.get(
            "/api/v1/admin/intelligence/overview",
            headers=self.citizen_headers,
            params={"department_id": 99999},
        )
        self.assertEqual(invalid_department.status_code, 403)

    def test_empty_aggregates_and_reports_are_safe(self) -> None:
        response = self.client.get(
            "/api/v1/admin/intelligence/overview",
            headers=self.admin_headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["complaints"], 0)
        self.assertEqual(response.json()["scheme_applications"], 0)
        self.assertEqual(response.json()["service_requests"], 0)
        self.assertEqual(response.json()["pending_workload"], 0)

        with (
            patch(
                "app.services.ai_insights.gemini_service.is_configured",
                return_value=False,
            ),
            patch(
                "app.services.ai_insights.gemini_service.generate_text"
            ) as generate_text,
        ):
            insights = self.client.get(
                "/api/v1/admin/intelligence/ai-insights",
                headers=self.admin_headers,
            )
        self.assertEqual(insights.status_code, 200, insights.text)
        self.assertEqual(insights.json()["generated_by"], "deterministic_fallback")
        self.assertEqual(insights.json()["insights"], [])
        generate_text.assert_not_called()

        report = self.client.get(
            "/api/v1/admin/intelligence/reports",
            headers=self.admin_headers,
        )
        self.assertEqual(report.status_code, 200, report.text)
        self.assertIn("module,metric,group,value", report.text)
        self.assertNotIn("citizen-analytics@example.test", report.text)

    def test_ai_receives_aggregates_only_and_invalid_selection_falls_back(self) -> None:
        self._seed_operational_records()
        with self.session_factory() as db:
            self._add_complaint(
                db,
                status="pending",
                created_at=self.now,
                department_id=self.department_id,
                title="PERSONAL-TITLE-DO-NOT-SEND",
                description="PERSONAL-DESCRIPTION-DO-NOT-SEND",
            )
            self._add_request(
                db,
                status="SUBMITTED",
                submitted_at=self.now,
                reference_number="PERSONAL-REFERENCE-DO-NOT-SEND",
                request_details="PERSONAL-REQUEST-DETAILS-DO-NOT-SEND",
            )
            db.commit()

        with (
            patch(
                "app.services.ai_insights.gemini_service.is_configured",
                return_value=True,
            ),
            patch(
                "app.services.ai_insights.gemini_service.generate_text",
                return_value='{"selected_ids":["pending_workload"]}',
            ) as generate_text,
        ):
            response = self.client.get(
                "/api/v1/admin/intelligence/ai-insights",
                headers=self.admin_headers,
            )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["generated_by"], "gemini_priority")
        prompt = generate_text.call_args.args[0]
        self.assertNotIn("PERSONAL-TITLE-DO-NOT-SEND", prompt)
        self.assertNotIn("PERSONAL-DESCRIPTION-DO-NOT-SEND", prompt)
        self.assertNotIn("PERSONAL-REQUEST-DETAILS-DO-NOT-SEND", prompt)
        self.assertNotIn("PERSONAL-REFERENCE-DO-NOT-SEND", prompt)
        self.assertNotIn("citizen-analytics@example.test", prompt)
        self.assertNotIn("Synthetic Housing Support", prompt)
        self.assertIn('"topic"', prompt)
        self.assertNotIn("PERSONAL-REQUEST-DETAILS-DO-NOT-SEND", response.text)

        with (
            patch(
                "app.services.ai_insights.gemini_service.is_configured",
                return_value=True,
            ),
            patch(
                "app.services.ai_insights.gemini_service.generate_text",
                return_value='{"selected_ids":["invented_fact"]}',
            ),
        ):
            fallback = self.client.get(
                "/api/v1/admin/intelligence/ai-insights",
                headers=self.admin_headers,
            )
        self.assertEqual(fallback.status_code, 200, fallback.text)
        self.assertEqual(fallback.json()["generated_by"], "deterministic_fallback")

        with (
            patch(
                "app.services.ai_insights.gemini_service.is_configured",
                return_value=True,
            ),
            patch(
                "app.services.ai_insights.gemini_service.generate_text",
                side_effect=GeminiProviderError("provider unavailable"),
            ),
        ):
            provider_fallback = self.client.get(
                "/api/v1/admin/intelligence/ai-insights",
                headers=self.admin_headers,
            )
        self.assertEqual(provider_fallback.status_code, 200, provider_fallback.text)
        self.assertEqual(
            provider_fallback.json()["generated_by"], "deterministic_fallback"
        )

    def test_csv_export_escapes_formula_labels_and_contains_no_citizen_rows(self) -> None:
        self._seed_operational_records()
        with self.session_factory() as db:
            department = db.get(Department, self.department_id)
            department.department_name = "=HYPERLINK(\"https://example.test\")"
            db.commit()
        report = self.client.get(
            "/api/v1/admin/intelligence/reports",
            headers=self.admin_headers,
        )
        self.assertEqual(report.status_code, 200, report.text)
        self.assertIn("'=HYPERLINK", report.text)
        self.assertNotIn("Synthetic request details", report.text)
        self.assertNotIn("citizen-analytics@example.test", report.text)


if __name__ == "__main__":
    unittest.main()
