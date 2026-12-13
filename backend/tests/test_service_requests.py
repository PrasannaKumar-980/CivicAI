import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from unittest.mock import patch

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import app
from app.models import (
    Department,
    GovernmentService,
    Notification,
    ServiceRequest,
    ServiceRequestHistory,
    User,
)
from app.services.document_scanner import (
    DocumentScannerError,
    get_document_scanner,
)
from app.services.document_storage import (
    LocalDocumentStorage,
    get_document_storage,
)

PDF_CONTENT = b"%PDF-1.7\nsynthetic supporting document\n%%EOF"


class FailingScanner:
    def scan(self, _content: bytes, _extension: str):
        raise DocumentScannerError("Sensitive scanner output must not be logged")


class ServiceRequestApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite+pysqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
        )
        self.previous_overrides = app.dependency_overrides.copy()
        self.temp_directory = tempfile.TemporaryDirectory()
        self.storage = LocalDocumentStorage(
            Path(self.temp_directory.name) / "private-documents"
        )
        app.dependency_overrides[get_document_storage] = lambda: self.storage
        app.dependency_overrides[get_document_scanner] = lambda: None

        def override_get_db():
            with self.session_factory() as db:
                yield db

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        with self.session_factory() as db:
            self.department = Department(
                department_name="Synthetic Civic Services",
                description="Synthetic service test department.",
                is_active=True,
            )
            self.other_department = Department(
                department_name="Synthetic Records Office",
                description="A separate synthetic test department.",
                is_active=True,
            )
            db.add_all([self.department, self.other_department])
            db.flush()
            self.citizen = self._add_user(
                db, "citizen", "citizen@example.test"
            )
            self.other_citizen = self._add_user(
                db, "citizen", "other-citizen@example.test"
            )
            self.officer = self._add_user(
                db,
                "officer",
                "officer@example.test",
                self.department.id,
            )
            self.other_officer = self._add_user(
                db,
                "officer",
                "other-officer@example.test",
                self.other_department.id,
            )
            self.admin = self._add_user(db, "admin", "admin@example.test")
            self.service = GovernmentService(
                department_id=self.department.id,
                name="Synthetic Address Certificate",
                category="Records",
                description="A fictional service used by automated tests.",
                eligibility_information="Synthetic requirements only.",
                required_documents=["Proof of address"],
                application_procedure="Submit a test request.",
                source_url="https://gov.example.test/address",
                is_active=True,
            )
            db.add(self.service)
            db.commit()
            for record in (
                self.citizen,
                self.other_citizen,
                self.officer,
                self.other_officer,
                self.admin,
                self.department,
                self.other_department,
                self.service,
            ):
                db.refresh(record)
            self.citizen_id = self.citizen.id
            self.other_citizen_id = self.other_citizen.id
            self.officer_id = self.officer.id
            self.other_officer_id = self.other_officer.id
            self.admin_id = self.admin.id
            self.department_id = self.department.id
            self.other_department_id = self.other_department.id
            self.service_id = self.service.id

        self.citizen_headers = self._headers(self.citizen_id, "citizen")
        self.other_citizen_headers = self._headers(
            self.other_citizen_id, "citizen"
        )
        self.officer_headers = self._headers(self.officer_id, "officer")
        self.other_officer_headers = self._headers(
            self.other_officer_id, "officer"
        )
        self.admin_headers = self._headers(self.admin_id, "admin")

    def tearDown(self) -> None:
        self.client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous_overrides)
        self.engine.dispose()
        self.temp_directory.cleanup()

    @staticmethod
    def _add_user(
        db,
        role: str,
        email: str,
        department_id: int | None = None,
    ) -> User:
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

    def _create_draft(self, headers: dict[str, str] | None = None) -> dict:
        response = self.client.post(
            "/api/v1/service-requests/",
            headers=headers or self.citizen_headers,
            json={
                "service_id": self.service_id,
                "request_details": "Synthetic request details for testing.",
            },
        )
        self.assertEqual(response.status_code, 201, response.text)
        return response.json()

    def _submit(self, headers: dict[str, str] | None = None) -> dict:
        draft = self._create_draft(headers)
        response = self.client.post(
            f"/api/v1/service-requests/{draft['id']}/submit",
            headers=headers or self.citizen_headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def _assign(
        self,
        request_id: int,
        *,
        officer_id: int | None = None,
        due_at: datetime | None = None,
    ):
        body = {"officer_id": officer_id or self.officer_id}
        if due_at is not None:
            body["due_at"] = due_at.isoformat()
        return self.client.post(
            f"/api/v1/service-requests/{request_id}/assign",
            headers=self.admin_headers,
            json=body,
        )

    def test_submit_review_information_response_and_notification_history(self) -> None:
        draft = self._create_draft()
        self.assertTrue(draft["reference_number"].startswith("SRQ-"))
        self.assertEqual(draft["status"], "DRAFT")
        self.assertNotIn("citizen_user_id", draft)
        self.assertNotIn("citizen@example.test", str(draft))
        self.assertEqual(draft["required_documents"], ["Proof of address"])

        submitted = self.client.post(
            f"/api/v1/service-requests/{draft['id']}/submit",
            headers=self.citizen_headers,
        )
        self.assertEqual(submitted.status_code, 200, submitted.text)
        self.assertEqual(submitted.json()["status"], "SUBMITTED")
        duplicate = self.client.post(
            f"/api/v1/service-requests/{draft['id']}/submit",
            headers=self.citizen_headers,
        )
        self.assertEqual(duplicate.status_code, 409)

        assigned = self._assign(draft["id"])
        self.assertEqual(assigned.status_code, 200, assigned.text)
        self.assertEqual(assigned.json()["assigned_officer_name"], "Synthetic Officer")
        started = self.client.patch(
            f"/api/v1/service-requests/{draft['id']}/status",
            headers=self.officer_headers,
            json={
                "status": "UNDER_REVIEW",
                "public_message": "An officer has started reviewing this request.",
                "internal_remark": "Synthetic internal review note.",
            },
        )
        self.assertEqual(started.status_code, 200, started.text)

        requested = self.client.post(
            f"/api/v1/service-requests/{draft['id']}/additional-information",
            headers=self.officer_headers,
            json={
                "public_message": "Please provide the listed proof of address.",
                "internal_remark": "Check the submitted document category.",
            },
        )
        self.assertEqual(requested.status_code, 200, requested.text)
        self.assertEqual(
            requested.json()["status"], "ADDITIONAL_INFORMATION_REQUIRED"
        )
        response = self.client.post(
            f"/api/v1/service-requests/{draft['id']}/additional-information/response",
            headers=self.citizen_headers,
            json={"message": "The requested proof is attached."},
        )
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["status"], "RESUBMITTED")

        completed = self.client.patch(
            f"/api/v1/service-requests/{draft['id']}/status",
            headers=self.officer_headers,
            json={
                "status": "IN_PROGRESS",
                "public_message": "The request is being processed.",
                "internal_remark": "Processing note.",
            },
        )
        self.assertEqual(completed.status_code, 200, completed.text)
        completed = self.client.patch(
            f"/api/v1/service-requests/{draft['id']}/status",
            headers=self.officer_headers,
            json={
                "status": "COMPLETED",
                "public_message": "The service request has been completed.",
            },
        )
        self.assertEqual(completed.status_code, 200, completed.text)
        invalid_reopen = self.client.patch(
            f"/api/v1/service-requests/{draft['id']}/status",
            headers=self.admin_headers,
            json={
                "status": "UNDER_REVIEW",
                "public_message": "Attempt to reopen.",
            },
        )
        self.assertEqual(invalid_reopen.status_code, 409)

        citizen_history = self.client.get(
            f"/api/v1/service-requests/{draft['id']}/history",
            headers=self.citizen_headers,
        )
        self.assertEqual(citizen_history.status_code, 200)
        self.assertTrue(
            all(item["internal_remark"] is None for item in citizen_history.json())
        )
        officer_history = self.client.get(
            f"/api/v1/service-requests/{draft['id']}/history",
            headers=self.officer_headers,
        )
        self.assertIn(
            "Synthetic internal review note.",
            [item["internal_remark"] for item in officer_history.json()],
        )
        admin_history = self.client.get(
            "/api/v1/service-requests/admin/history",
            headers=self.admin_headers,
            params={"service_request_id": draft["id"]},
        )
        self.assertEqual(admin_history.status_code, 200)
        self.assertTrue(
            any(item["actor_user_id"] == self.officer_id for item in admin_history.json())
        )
        notifications = self.client.get(
            "/api/v1/notifications/",
            headers=self.citizen_headers,
        )
        self.assertEqual(notifications.status_code, 200)
        service_notifications = [
            item
            for item in notifications.json()
            if item["service_request_id"] == draft["id"]
        ]
        self.assertGreaterEqual(len(service_notifications), 4)
        self.assertTrue(all(not item["is_read"] for item in service_notifications))
        first_notification = service_notifications[0]
        marked = self.client.patch(
            f"/api/v1/notifications/{first_notification['id']}/read",
            headers=self.citizen_headers,
        )
        self.assertEqual(marked.status_code, 200)
        self.assertTrue(marked.json()["is_read"])

        with self.session_factory() as db:
            saved = db.get(ServiceRequest, draft["id"])
            self.assertEqual(saved.status, "COMPLETED")
            history = list(
                db.scalars(
                    select(ServiceRequestHistory).where(
                        ServiceRequestHistory.service_request_id == draft["id"]
                    )
                )
            )
            self.assertGreaterEqual(len(history), 7)
            event_keys = list(
                db.scalars(
                    select(Notification.event_key).where(
                        Notification.service_request_id == draft["id"]
                    )
                )
            )
            self.assertEqual(len(event_keys), len(set(event_keys)))

    def test_ownership_department_assignment_and_role_restrictions(self) -> None:
        request = self._submit()
        forbidden_create = self.client.post(
            "/api/v1/service-requests/",
            headers=self.officer_headers,
            json={
                "service_id": self.service_id,
                "request_details": "Not a citizen request.",
            },
        )
        self.assertEqual(forbidden_create.status_code, 403)
        self.assertEqual(
            self.client.get(
                f"/api/v1/service-requests/{request['id']}",
                headers=self.other_citizen_headers,
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                f"/api/v1/service-requests/{request['id']}",
                headers=self.officer_headers,
            ).status_code,
            404,
        )
        wrong_department = self._assign(
            request["id"], officer_id=self.other_officer_id
        )
        self.assertEqual(wrong_department.status_code, 422)
        assigned = self._assign(request["id"])
        self.assertEqual(assigned.status_code, 200, assigned.text)
        unauthorized_assignment = self.client.post(
            f"/api/v1/service-requests/{request['id']}/assign",
            headers=self.citizen_headers,
            json={"officer_id": self.officer_id},
        )
        self.assertEqual(unauthorized_assignment.status_code, 403)
        unauthorized_monitoring = self.client.get(
            "/api/v1/service-requests/admin",
            headers=self.citizen_headers,
        )
        self.assertEqual(unauthorized_monitoring.status_code, 403)
        unauthorized_statistics = self.client.get(
            "/api/v1/service-requests/admin/statistics",
            headers=self.officer_headers,
        )
        self.assertEqual(unauthorized_statistics.status_code, 403)
        assigned_list = self.client.get(
            "/api/v1/service-requests/officer/assigned",
            headers=self.officer_headers,
        )
        self.assertEqual(assigned_list.json()["total"], 1)
        other_assigned_list = self.client.get(
            "/api/v1/service-requests/officer/assigned",
            headers=self.other_officer_headers,
        )
        self.assertEqual(other_assigned_list.json()["items"], [])
        unauthorized_review = self.client.patch(
            f"/api/v1/service-requests/{request['id']}/status",
            headers=self.other_officer_headers,
            json={
                "status": "UNDER_REVIEW",
                "public_message": "Unauthorized review attempt.",
            },
        )
        self.assertEqual(unauthorized_review.status_code, 404)
        self.assertEqual(
            self.client.get(
                f"/api/v1/service-requests/{request['id']}",
                headers=self.officer_headers,
            ).status_code,
            200,
        )
        self.assertEqual(
            self.client.get(
                f"/api/v1/service-requests/{request['id']}",
                headers=self.other_officer_headers,
            ).status_code,
            404,
        )
        citizen_list = self.client.get(
            "/api/v1/service-requests/",
            headers=self.other_citizen_headers,
        )
        self.assertEqual(citizen_list.status_code, 200)
        self.assertEqual(citizen_list.json()["items"], [])
        self.assertNotIn("request_details", str(citizen_list.json()))
        admin_list = self.client.get(
            "/api/v1/service-requests/admin",
            headers=self.admin_headers,
        )
        self.assertEqual(admin_list.status_code, 200)
        self.assertEqual(admin_list.json()["total"], 1)

    def test_invalid_transitions_and_service_availability(self) -> None:
        draft = self._create_draft()
        unavailable = self.client.patch(
            f"/api/v1/service-requests/{draft['id']}/status",
            headers=self.admin_headers,
            json={"status": "IN_PROGRESS", "public_message": "Invalid transition."},
        )
        self.assertEqual(unavailable.status_code, 409)
        with self.session_factory() as db:
            service = db.get(GovernmentService, self.service_id)
            service.is_active = False
            db.commit()
        unavailable_submission = self.client.post(
            f"/api/v1/service-requests/{draft['id']}/submit",
            headers=self.citizen_headers,
        )
        self.assertEqual(unavailable_submission.status_code, 409)
        create_inactive = self.client.post(
            "/api/v1/service-requests/",
            headers=self.citizen_headers,
            json={
                "service_id": self.service_id,
                "request_details": "Attempt using inactive service.",
            },
        )
        self.assertEqual(create_inactive.status_code, 404)
        with self.session_factory() as db:
            service = db.get(GovernmentService, self.service_id)
            department = db.get(Department, self.department_id)
            service.is_active = True
            department.is_active = False
            db.commit()
        inactive_department = self.client.post(
            "/api/v1/service-requests/",
            headers=self.citizen_headers,
            json={
                "service_id": self.service_id,
                "request_details": "Attempt using inactive department.",
            },
        )
        self.assertEqual(inactive_department.status_code, 404)

    def test_admin_filters_pagination_statistics_and_due_dates(self) -> None:
        first = self._submit()
        second = self._submit()
        past_due = datetime.now(timezone.utc) - timedelta(days=1)
        assigned = self._assign(first["id"], due_at=past_due)
        self.assertEqual(assigned.status_code, 200, assigned.text)

        today = datetime.now(timezone.utc).date().isoformat()
        filtered = self.client.get(
            "/api/v1/service-requests/admin",
            headers=self.admin_headers,
            params={
                "department_id": self.department_id,
                "officer_id": self.officer_id,
                "status": "SUBMITTED",
                "created_from": today,
                "created_to": today,
                "offset": 0,
                "limit": 1,
            },
        )
        self.assertEqual(filtered.status_code, 200, filtered.text)
        self.assertEqual(filtered.json()["total"], 1)
        self.assertEqual(len(filtered.json()["items"]), 1)
        invalid_dates = self.client.get(
            "/api/v1/service-requests/admin",
            headers=self.admin_headers,
            params={"created_from": "2025-02-02", "created_to": "2025-01-01"},
        )
        self.assertEqual(invalid_dates.status_code, 422)

        statistics = self.client.get(
            "/api/v1/service-requests/admin/statistics",
            headers=self.admin_headers,
        )
        self.assertEqual(statistics.status_code, 200, statistics.text)
        self.assertEqual(statistics.json()["total"], 2)
        self.assertEqual(statistics.json()["pending"], 2)
        self.assertEqual(statistics.json()["overdue"], 1)

    def test_private_supporting_documents_and_authorized_downloads(self) -> None:
        request = self._submit()
        upload = self.client.post(
            f"/api/v1/service-requests/{request['id']}/documents",
            headers=self.citizen_headers,
            data={"document_type": "Proof of address"},
            files={"file": ("proof.pdf", PDF_CONTENT, "application/pdf")},
        )
        self.assertEqual(upload.status_code, 201, upload.text)
        document = upload.json()
        self.assertEqual(document["security_scan_status"], "NOT_CONFIGURED")
        self.assertNotIn("storage_key", document)
        self.assertNotIn("path", document)
        self.assertEqual(
            self.client.get(
                f"/api/v1/service-requests/{request['id']}/documents",
                headers=self.citizen_headers,
            ).json()[0]["id"],
            document["id"],
        )
        self.assertEqual(
            self.client.get(
                f"/api/v1/service-requests/{request['id']}/documents/{document['id']}/download",
                headers=self.other_citizen_headers,
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                f"/api/v1/service-requests/{request['id']}/documents/{document['id']}/download",
                headers=self.officer_headers,
            ).status_code,
            404,
        )
        assigned = self._assign(request["id"])
        self.assertEqual(assigned.status_code, 200, assigned.text)
        for headers in (self.citizen_headers, self.officer_headers, self.admin_headers):
            downloaded = self.client.get(
                f"/api/v1/service-requests/{request['id']}/documents/{document['id']}/download",
                headers=headers,
            )
            self.assertEqual(downloaded.status_code, 200, downloaded.text)
            self.assertEqual(downloaded.content, PDF_CONTENT)
            self.assertEqual(downloaded.headers["cache-control"], "private, no-store")
            self.assertEqual(downloaded.headers["x-content-type-options"], "nosniff")

        other_request = self._submit()
        cross_request_download = self.client.get(
            f"/api/v1/service-requests/{other_request['id']}/documents/{document['id']}/download",
            headers=self.citizen_headers,
        )
        self.assertEqual(cross_request_download.status_code, 404)
        history = self.client.get(
            f"/api/v1/service-requests/{request['id']}/history",
            headers=self.citizen_headers,
        )
        self.assertTrue(
            any(item["event_type"] == "document_uploaded" for item in history.json())
        )
        self.assertTrue(
            any(item["event_type"] == "document_downloaded" for item in history.json())
        )

    def test_document_upload_validation_and_configured_size_limit(self) -> None:
        request = self._submit()
        endpoint = f"/api/v1/service-requests/{request['id']}/documents"
        invalid_type = self.client.post(
            endpoint,
            headers=self.citizen_headers,
            data={"document_type": "Proof of address"},
            files={"file": ("proof.exe", PDF_CONTENT, "application/pdf")},
        )
        self.assertEqual(invalid_type.status_code, 415)
        invalid_signature = self.client.post(
            endpoint,
            headers=self.citizen_headers,
            data={"document_type": "Proof of address"},
            files={"file": ("proof.pdf", b"not a pdf", "application/pdf")},
        )
        self.assertEqual(invalid_signature.status_code, 415)
        invalid_mime_type = self.client.post(
            endpoint,
            headers=self.citizen_headers,
            data={"document_type": "Proof of address"},
            files={"file": ("proof.pdf", PDF_CONTENT, "application/octet-stream")},
        )
        self.assertEqual(invalid_mime_type.status_code, 415)
        invalid_requirement = self.client.post(
            endpoint,
            headers=self.citizen_headers,
            data={"document_type": "Unlisted item"},
            files={"file": ("proof.pdf", PDF_CONTENT, "application/pdf")},
        )
        self.assertEqual(invalid_requirement.status_code, 422)
        path_filename = self.client.post(
            endpoint,
            headers=self.citizen_headers,
            data={"document_type": "Proof of address"},
            files={"file": ("../proof.pdf", PDF_CONTENT, "application/pdf")},
        )
        self.assertEqual(path_filename.status_code, 400)
        with patch.object(settings, "DOCUMENT_MAX_UPLOAD_SIZE_BYTES", 16):
            oversized = self.client.post(
                endpoint,
                headers=self.citizen_headers,
                data={"document_type": "Proof of address"},
                files={
                    "file": (
                        "proof.pdf",
                        b"%PDF-1.7\n" + (b"x" * 20),
                        "application/pdf",
                    )
                },
            )
        self.assertEqual(oversized.status_code, 413)

    def test_scanner_error_is_recorded_without_claiming_clean_status(self) -> None:
        request = self._submit()
        app.dependency_overrides[get_document_scanner] = lambda: FailingScanner()
        response = self.client.post(
            f"/api/v1/service-requests/{request['id']}/documents",
            headers=self.citizen_headers,
            data={"document_type": "Proof of address"},
            files={"file": ("proof.pdf", PDF_CONTENT, "application/pdf")},
        )
        self.assertEqual(response.status_code, 201, response.text)
        self.assertEqual(response.json()["security_scan_status"], "ERROR")


if __name__ == "__main__":
    unittest.main()
