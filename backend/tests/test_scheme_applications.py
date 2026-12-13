import unittest

from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import app
from app.models import GovernmentScheme, Notification, User
from app.models.scheme_application import generate_application_reference_number
from app.schemas.scheme_application import (
    AdditionalInformationRequest,
    ApplicationReviewUpdate,
    SchemeApplicationCreate,
)


class SchemeApplicationApiTests(unittest.TestCase):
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
        with self.session_factory() as db:
            self.citizen = self._add_user(db, "citizen", "owner@example.test")
            self.other_citizen = self._add_user(
                db, "citizen", "other@example.test"
            )
            self.officer = self._add_user(db, "officer", "officer@example.test")
            self.other_officer = self._add_user(
                db, "officer", "other-officer@example.test"
            )
            self.admin = self._add_user(db, "admin", "admin@example.test")
            self.scheme = GovernmentScheme(
                name="Community Education Benefit",
                category="education",
                description="A fictional public education benefit.",
                eligibility_criteria="Check the published program rules.",
                required_documents=["Proof of enrollment"],
                eligibility_rules={},
                application_procedure="Apply through the official program portal.",
                source_url="https://gov.example.test/education",
                is_active=True,
            )
            db.add(self.scheme)
            db.commit()
            db.refresh(self.scheme)
            self.citizen_id = self.citizen.id
            self.other_citizen_id = self.other_citizen.id
            self.officer_id = self.officer.id
            self.other_officer_id = self.other_officer.id
            self.admin_id = self.admin.id
            self.scheme_id = self.scheme.id

        self.citizen_headers = self._headers(self.citizen_id, "citizen")
        self.other_citizen_headers = self._headers(self.other_citizen_id, "citizen")
        self.officer_headers = self._headers(self.officer_id, "officer")
        self.other_officer_headers = self._headers(self.other_officer_id, "officer")
        self.admin_headers = self._headers(self.admin_id, "admin")

    def tearDown(self) -> None:
        self.client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous_overrides)
        self.engine.dispose()

    @staticmethod
    def _add_user(db, role: str, email: str) -> User:
        user = User(
            name=f"Test {role.title()}",
            email=email,
            password_hash="test-hash",
            role=role,
        )
        db.add(user)
        db.flush()
        return user

    @staticmethod
    def _headers(user_id: int, role: str) -> dict[str, str]:
        token = create_access_token(user_id, role)
        return {"Authorization": f"Bearer {token}"}

    def _create_and_submit(self) -> dict:
        created = self.client.post(
            "/api/v1/scheme-applications/",
            headers=self.citizen_headers,
            json={"scheme_id": self.scheme_id},
        )
        self.assertEqual(created.status_code, 201, created.text)
        self.assertEqual(created.json()["status"], "DRAFT")
        submitted = self.client.post(
            f"/api/v1/scheme-applications/{created.json()['id']}/submit",
            headers=self.citizen_headers,
        )
        self.assertEqual(submitted.status_code, 200, submitted.text)
        self.assertEqual(submitted.json()["status"], "SUBMITTED")
        return submitted.json()

    def test_application_lifecycle_history_and_notifications(self) -> None:
        created = self.client.post(
            "/api/v1/scheme-applications/",
            headers=self.citizen_headers,
            json={"scheme_id": self.scheme_id, "documents": ["must not be accepted"]},
        )
        self.assertEqual(created.status_code, 422)

        draft = self.client.post(
            "/api/v1/scheme-applications/",
            headers=self.citizen_headers,
            json={"scheme_id": self.scheme_id},
        )
        self.assertEqual(draft.status_code, 201, draft.text)
        self.assertTrue(draft.json()["reference_number"].startswith("SCA-"))
        self.assertNotIn("owner@example.test", draft.text)
        self.assertNotIn("citizen_user_id", draft.text)
        application_id = draft.json()["id"]

        submitted = self.client.post(
            f"/api/v1/scheme-applications/{application_id}/submit",
            headers=self.citizen_headers,
        )
        self.assertEqual(submitted.status_code, 200, submitted.text)
        self.assertIsNotNone(submitted.json()["submitted_at"])
        duplicate_submit = self.client.post(
            f"/api/v1/scheme-applications/{application_id}/submit",
            headers=self.citizen_headers,
        )
        self.assertEqual(duplicate_submit.status_code, 409)

        owner_list = self.client.get(
            "/api/v1/scheme-applications/",
            headers=self.citizen_headers,
        )
        self.assertEqual(
            [item["id"] for item in owner_list.json()],
            [application_id],
        )
        other_owner = self.client.get(
            f"/api/v1/scheme-applications/{application_id}",
            headers=self.other_citizen_headers,
        )
        self.assertEqual(other_owner.status_code, 404)
        other_owner_history = self.client.get(
            f"/api/v1/scheme-applications/{application_id}/history",
            headers=self.other_citizen_headers,
        )
        self.assertEqual(other_owner_history.status_code, 404)

        unassigned_officer = self.client.get(
            f"/api/v1/scheme-applications/{application_id}",
            headers=self.officer_headers,
        )
        self.assertEqual(unassigned_officer.status_code, 404)
        self.assertEqual(
            self.client.get(
                "/api/v1/scheme-applications/officer/assigned",
                headers=self.officer_headers,
            ).json(),
            [],
        )

        assigned = self.client.post(
            f"/api/v1/scheme-applications/{application_id}/assign",
            headers=self.admin_headers,
            json={"officer_id": self.officer_id},
        )
        self.assertEqual(assigned.status_code, 200, assigned.text)
        self.assertEqual(assigned.json()["assigned_officer_id"], self.officer_id)
        self.assertEqual(
            self.client.get(
                f"/api/v1/scheme-applications/{application_id}",
                headers=self.other_officer_headers,
            ).status_code,
            404,
        )
        wrong_officer_update = self.client.patch(
            f"/api/v1/scheme-applications/{application_id}/status",
            headers=self.other_officer_headers,
            json={"status": "UNDER_REVIEW", "remark": "Unauthorized review."},
        )
        self.assertEqual(wrong_officer_update.status_code, 404)
        assigned_list = self.client.get(
            "/api/v1/scheme-applications/officer/assigned",
            headers=self.officer_headers,
        )
        self.assertEqual([item["id"] for item in assigned_list.json()], [application_id])

        premature_approval = self.client.patch(
            f"/api/v1/scheme-applications/{application_id}/status",
            headers=self.officer_headers,
            json={"status": "APPROVED", "remark": "Review has not started yet."},
        )
        self.assertEqual(premature_approval.status_code, 409)

        started = self.client.patch(
            f"/api/v1/scheme-applications/{application_id}/status",
            headers=self.officer_headers,
            json={"status": "UNDER_REVIEW", "remark": "Initial review completed."},
        )
        self.assertEqual(started.status_code, 200, started.text)
        self.assertEqual(started.json()["status"], "UNDER_REVIEW")

    def test_additional_information_and_officer_only_audit_remarks(self) -> None:
        application = self._create_and_submit()
        application_id = application["id"]
        self.client.post(
            f"/api/v1/scheme-applications/{application_id}/assign",
            headers=self.admin_headers,
            json={"officer_id": self.officer_id},
        )
        self.client.patch(
            f"/api/v1/scheme-applications/{application_id}/status",
            headers=self.officer_headers,
            json={"status": "UNDER_REVIEW", "remark": "Internal review remark."},
        )

        request = self.client.post(
            f"/api/v1/scheme-applications/{application_id}/additional-information",
            headers=self.officer_headers,
            json={
                "message": "Please provide an updated enrollment confirmation.",
                "internal_remark": "Verify the date range before making a decision.",
            },
        )
        self.assertEqual(request.status_code, 200, request.text)
        self.assertEqual(request.json()["status"], "ADDITIONAL_INFORMATION_REQUIRED")
        citizen_timeline = self.client.get(
            f"/api/v1/scheme-applications/{application_id}/history",
            headers=self.citizen_headers,
        )
        citizen_entries = citizen_timeline.json()
        self.assertIn(
            "Please provide an updated enrollment confirmation.",
            [entry["public_message"] for entry in citizen_entries],
        )
        self.assertTrue(
            all(entry["internal_remark"] is None for entry in citizen_entries)
        )
        self.assertNotIn("Verify the date range", citizen_timeline.text)

        response = self.client.post(
            f"/api/v1/scheme-applications/{application_id}/additional-information/response",
            headers=self.citizen_headers,
            json={"message": "The updated confirmation is now available."},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["status"], "SUBMITTED")

        officer_timeline = self.client.get(
            f"/api/v1/scheme-applications/{application_id}/history",
            headers=self.officer_headers,
        )
        self.assertIn("Verify the date range", officer_timeline.text)
        self.assertIn("Internal review remark.", officer_timeline.text)
        self.assertIn("The updated confirmation is now available.", officer_timeline.text)

        approved = self.client.patch(
            f"/api/v1/scheme-applications/{application_id}/status",
            headers=self.officer_headers,
            json={"status": "UNDER_REVIEW", "remark": "Follow-up review completed."},
        )
        self.assertEqual(approved.status_code, 200)
        approved = self.client.patch(
            f"/api/v1/scheme-applications/{application_id}/status",
            headers=self.officer_headers,
            json={"status": "APPROVED", "remark": "Approved under published criteria."},
        )
        self.assertEqual(approved.status_code, 200, approved.text)
        self.assertEqual(approved.json()["status"], "APPROVED")
        no_reopen = self.client.patch(
            f"/api/v1/scheme-applications/{application_id}/status",
            headers=self.officer_headers,
            json={"status": "UNDER_REVIEW", "remark": "Attempt to reopen."},
        )
        self.assertEqual(no_reopen.status_code, 409)

        with self.session_factory() as db:
            notifications = list(
                db.scalars(
                    select(Notification).where(
                        Notification.scheme_application_id == application_id
                    )
                )
            )
        self.assertGreaterEqual(len(notifications), 4)
        self.assertTrue(all(item.complaint_id is None for item in notifications))
        self.assertNotIn(
            "Internal review remark.",
            str([item.message for item in notifications]),
        )
        inbox = self.client.get(
            "/api/v1/notifications/",
            headers=self.citizen_headers,
        )
        self.assertEqual(inbox.status_code, 200, inbox.text)
        application_events = [
            item
            for item in inbox.json()
            if item["scheme_application_id"] == application_id
        ]
        self.assertTrue(application_events)
        self.assertTrue(all(item["complaint_id"] is None for item in application_events))
        self.assertNotIn("Internal review remark.", inbox.text)

    def test_admin_monitoring_assignment_authorization_and_inactive_schemes(self) -> None:
        application = self._create_and_submit()
        application_id = application["id"]
        draft = self.client.post(
            "/api/v1/scheme-applications/",
            headers=self.citizen_headers,
            json={"scheme_id": self.scheme_id},
        )
        self.assertEqual(draft.status_code, 201)
        self.assertEqual(
            self.client.get(
                "/api/v1/scheme-applications/admin",
                headers=self.citizen_headers,
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                "/api/v1/scheme-applications/admin/officers",
                headers=self.officer_headers,
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/v1/scheme-applications/{application_id}/status",
                headers=self.citizen_headers,
                json={"status": "UNDER_REVIEW", "remark": "Unauthorized"},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                f"/api/v1/scheme-applications/{application_id}/assign",
                headers=self.admin_headers,
                json={"officer_id": 999_999},
            ).status_code,
            400,
        )
        assigned = self.client.post(
            f"/api/v1/scheme-applications/{application_id}/assign",
            headers=self.admin_headers,
            json={"officer_id": self.officer_id},
        )
        self.assertEqual(assigned.status_code, 200)
        self.assertEqual(
            self.client.get(
                "/api/v1/scheme-applications/admin?status=SUBMITTED",
                headers=self.admin_headers,
            ).json()[0]["id"],
            application_id,
        )
        self.assertEqual(
            self.client.get(
                "/api/v1/scheme-applications/admin/officers",
                headers=self.admin_headers,
            ).status_code,
            200,
        )

        with self.session_factory() as db:
            scheme = db.get(GovernmentScheme, self.scheme_id)
            scheme.is_active = False
            db.commit()
        inactive_draft_submission = self.client.post(
            f"/api/v1/scheme-applications/{draft.json()['id']}/submit",
            headers=self.citizen_headers,
        )
        self.assertEqual(inactive_draft_submission.status_code, 409)
        inactive = self.client.post(
            "/api/v1/scheme-applications/",
            headers=self.citizen_headers,
            json={"scheme_id": self.scheme_id},
        )
        self.assertEqual(inactive.status_code, 404)


class SchemeApplicationInputTests(unittest.TestCase):
    def test_reference_numbers_are_unique_and_have_a_fixed_prefix(self) -> None:
        references = {
            generate_application_reference_number()
            for _ in range(20)
        }
        self.assertEqual(len(references), 20)
        self.assertTrue(all(reference.startswith("SCA-") for reference in references))

    def test_request_schemas_normalize_text_and_reject_sensitive_extra_fields(self) -> None:
        self.assertEqual(
            ApplicationReviewUpdate(
                status="REJECTED",
                remark="  Criteria were not met.  ",
            ).remark,
            "Criteria were not met.",
        )
        self.assertEqual(
            AdditionalInformationRequest(
                message="  Provide an updated confirmation.  "
            ).message,
            "Provide an updated confirmation.",
        )
        with self.assertRaises(ValidationError):
            ApplicationReviewUpdate(status="APPROVED", remark="   ")
        with self.assertRaises(ValidationError):
            SchemeApplicationCreate(
                scheme_id=1,
                document_upload="must not be accepted",
            )


if __name__ == "__main__":
    unittest.main()
