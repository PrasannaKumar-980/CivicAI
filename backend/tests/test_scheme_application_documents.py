import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import create_access_token
from app.main import app
from app.models import (
    GovernmentScheme,
    Notification,
    SchemeApplicationDocument,
    SchemeApplicationDocumentHistory,
    User,
)
from app.services.document_scanner import (
    DocumentScannerError,
    ScanVerdict,
    get_document_scanner,
)
from app.services.document_storage import (
    LocalDocumentStorage,
    get_document_storage,
)

PDF_CONTENT = b"%PDF-1.7\nsynthetic document content\n%%EOF"


class FixedScanner:
    def __init__(self, verdict: ScanVerdict) -> None:
        self.verdict = verdict

    def scan(self, _content: bytes, _extension: str) -> ScanVerdict:
        return self.verdict


class FailingScanner:
    def scan(self, _content: bytes, _extension: str) -> ScanVerdict:
        raise DocumentScannerError("Sensitive scanner output must not be logged")


class SchemeApplicationDocumentApiTests(unittest.TestCase):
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
            self.citizen = self._add_user(db, "citizen", "citizen@example.test")
            self.other_citizen = self._add_user(
                db,
                "citizen",
                "other-citizen@example.test",
            )
            self.officer = self._add_user(db, "officer", "officer@example.test")
            self.other_officer = self._add_user(
                db,
                "officer",
                "other-officer@example.test",
            )
            self.admin = self._add_user(db, "admin", "admin@example.test")
            scheme = GovernmentScheme(
                name="Synthetic Education Scheme",
                category="education",
                description="Synthetic scheme used by document tests.",
                eligibility_criteria="Published rules apply.",
                required_documents=["Proof of enrollment"],
                eligibility_rules={},
                application_procedure="Use the official scheme portal.",
                source_url="https://gov.example.test/education",
                is_active=True,
            )
            db.add(scheme)
            db.commit()
            db.refresh(scheme)
            self.citizen_id = self.citizen.id
            self.other_citizen_id = self.other_citizen.id
            self.officer_id = self.officer.id
            self.other_officer_id = self.other_officer.id
            self.admin_id = self.admin.id
            self.scheme_id = scheme.id

        self.citizen_headers = self._headers(self.citizen_id, "citizen")
        self.other_citizen_headers = self._headers(
            self.other_citizen_id,
            "citizen",
        )
        self.officer_headers = self._headers(self.officer_id, "officer")
        self.other_officer_headers = self._headers(
            self.other_officer_id,
            "officer",
        )
        self.admin_headers = self._headers(self.admin_id, "admin")
        self.application = self._create_application()
        self.application_id = self.application["id"]

    def tearDown(self) -> None:
        self.client.close()
        app.dependency_overrides.clear()
        app.dependency_overrides.update(self.previous_overrides)
        self.engine.dispose()
        self.temp_directory.cleanup()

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

    def _create_application(self) -> dict:
        response = self.client.post(
            "/api/v1/scheme-applications/",
            headers=self.citizen_headers,
            json={"scheme_id": self.scheme_id},
        )
        self.assertEqual(response.status_code, 201, response.text)
        response = self.client.post(
            f"/api/v1/scheme-applications/{response.json()['id']}/submit",
            headers=self.citizen_headers,
        )
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def _upload(
        self,
        *,
        headers: dict | None = None,
        content: bytes = PDF_CONTENT,
        filename: str = "enrollment.pdf",
        content_type: str = "application/pdf",
        document_type: str = "Proof of enrollment",
        replaces_document_id: int | None = None,
    ):
        data = {"document_type": document_type}
        if replaces_document_id is not None:
            data["replaces_document_id"] = str(replaces_document_id)
        return self.client.post(
            f"/api/v1/scheme-applications/{self.application_id}/documents",
            headers=headers or self.citizen_headers,
            data=data,
            files={"file": (filename, content, content_type)},
        )

    def _assign_application(self) -> None:
        response = self.client.post(
            f"/api/v1/scheme-applications/{self.application_id}/assign",
            headers=self.admin_headers,
            json={"officer_id": self.officer_id},
        )
        self.assertEqual(response.status_code, 200, response.text)

    def test_upload_metadata_private_download_authorization_and_audit(self) -> None:
        uploaded = self._upload()
        self.assertEqual(uploaded.status_code, 201, uploaded.text)
        document = uploaded.json()
        self.assertEqual(document["status"], "PENDING_REVIEW")
        self.assertEqual(document["security_scan_status"], "NOT_CONFIGURED")
        self.assertEqual(document["document_type"], "Proof of enrollment")
        self.assertEqual(document["size_bytes"], len(PDF_CONTENT))
        self.assertNotIn("storage_key", uploaded.text)
        self.assertNotIn(str(self.storage.root), uploaded.text)
        self.assertNotIn("enrollment.pdf", uploaded.text)

        listing = self.client.get(
            f"/api/v1/scheme-applications/{self.application_id}/documents",
            headers=self.citizen_headers,
        )
        self.assertEqual(listing.status_code, 200, listing.text)
        self.assertEqual([item["id"] for item in listing.json()], [document["id"]])

        download = self.client.get(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document['id']}/download",
            headers=self.citizen_headers,
        )
        self.assertEqual(download.status_code, 200, download.text)
        self.assertEqual(download.content, PDF_CONTENT)
        self.assertEqual(download.headers["x-content-type-options"], "nosniff")
        self.assertIn("no-store", download.headers["cache-control"])
        self.assertNotIn(str(self.storage.root), download.headers["content-disposition"])

        other_owner = self.client.get(
            f"/api/v1/scheme-applications/{self.application_id}/documents",
            headers=self.other_citizen_headers,
        )
        self.assertEqual(other_owner.status_code, 404)
        other_download = self.client.get(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document['id']}/download",
            headers=self.other_citizen_headers,
        )
        self.assertEqual(other_download.status_code, 404)
        unassigned_officer = self.client.get(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document['id']}",
            headers=self.officer_headers,
        )
        self.assertEqual(unassigned_officer.status_code, 404)
        self.assertEqual(
            self.client.get(
                f"/api/v1/scheme-applications/{self.application_id}/documents/"
                f"{document['id']}/download",
                headers=self.other_officer_headers,
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.get(
                "/api/v1/scheme-applications/admin/documents",
                headers=self.citizen_headers,
            ).status_code,
            403,
        )

        history = self.client.get(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document['id']}/history",
            headers=self.citizen_headers,
        )
        self.assertEqual(history.status_code, 200, history.text)
        self.assertEqual(
            [entry["event_type"] for entry in history.json()],
            ["uploaded", "downloaded"],
        )

    def test_rejection_replacement_withdrawal_and_status_validation(self) -> None:
        uploaded = self._upload()
        document_id = uploaded.json()["id"]
        self._assign_application()

        rejected = self.client.post(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document_id}/review",
            headers=self.officer_headers,
            json={"status": "REJECTED", "remark": "Please provide a current copy."},
        )
        self.assertEqual(rejected.status_code, 200, rejected.text)
        self.assertEqual(rejected.json()["status"], "REJECTED")
        self.assertEqual(
            rejected.json()["review_remark"],
            "Please provide a current copy.",
        )

        replacement = self._upload(replaces_document_id=document_id)
        self.assertEqual(replacement.status_code, 201, replacement.text)
        replacement_data = replacement.json()
        self.assertEqual(replacement_data["replaces_document_id"], document_id)
        self.assertEqual(replacement_data["status"], "PENDING_REVIEW")

        duplicate_replacement = self._upload(replaces_document_id=document_id)
        self.assertEqual(duplicate_replacement.status_code, 409)

        withdrawn = self.client.post(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{replacement_data['id']}/withdraw",
            headers=self.citizen_headers,
        )
        self.assertEqual(withdrawn.status_code, 200, withdrawn.text)
        self.assertEqual(withdrawn.json()["status"], "WITHDRAWN")
        withdrawn_download = self.client.get(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{replacement_data['id']}/download",
            headers=self.citizen_headers,
        )
        self.assertEqual(withdrawn_download.status_code, 404)

        repeated_withdrawal = self.client.post(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{replacement_data['id']}/withdraw",
            headers=self.citizen_headers,
        )
        self.assertEqual(repeated_withdrawal.status_code, 409)
        document_history = self.client.get(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document_id}/history",
            headers=self.citizen_headers,
        )
        self.assertEqual(
            [entry["event_type"] for entry in document_history.json()],
            ["uploaded", "rejected", "replacement_submitted"],
        )

    def test_assigned_officer_verifies_and_notifies_citizen(self) -> None:
        uploaded = self._upload()
        document_id = uploaded.json()["id"]
        self._assign_application()
        forbidden = self.client.post(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document_id}/review",
            headers=self.other_officer_headers,
            json={"status": "VERIFIED"},
        )
        self.assertEqual(forbidden.status_code, 404)

        verified = self.client.post(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document_id}/review",
            headers=self.officer_headers,
            json={"status": "VERIFIED", "remark": "Required document reviewed."},
        )
        self.assertEqual(verified.status_code, 200, verified.text)
        self.assertEqual(verified.json()["status"], "VERIFIED")
        invalid_transition = self.client.post(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document_id}/review",
            headers=self.officer_headers,
            json={"status": "REJECTED", "remark": "Attempt to revise decision."},
        )
        self.assertEqual(invalid_transition.status_code, 409)

        notifications = self.client.get(
            "/api/v1/notifications/",
            headers=self.citizen_headers,
        )
        self.assertEqual(notifications.status_code, 200, notifications.text)
        self.assertTrue(
            any(
                "document verified" in item["title"].lower()
                for item in notifications.json()
            )
        )

    def test_upload_rejects_bad_extension_mime_signature_and_path(self) -> None:
        invalid_requests = (
            self._upload(
                filename="payload.exe",
                content_type="application/octet-stream",
            ),
            self._upload(content_type="text/plain"),
            self._upload(content=b"not a PDF"),
            self._upload(filename="../enrollment.pdf"),
        )
        self.assertTrue(
            all(response.status_code in {400, 415} for response in invalid_requests),
            [response.text for response in invalid_requests],
        )
        self.assertEqual(list(self.storage.root.iterdir()), [])

    def test_upload_enforces_configured_size_limit(self) -> None:
        with patch.object(settings, "DOCUMENT_MAX_UPLOAD_SIZE_BYTES", 32):
            oversized = self._upload(content=PDF_CONTENT + b"x" * 40)
        self.assertEqual(oversized.status_code, 413)
        self.assertEqual(list(self.storage.root.iterdir()), [])

    def test_upload_accepts_supported_image_signatures(self) -> None:
        image_files = (
            ("proof.png", b"\x89PNG\r\n\x1a\nsynthetic png", "image/png"),
            ("proof.JPG", b"\xff\xd8\xffsynthetic jpeg", "image/jpeg"),
        )
        responses = [
            self._upload(
                filename=filename,
                content=content,
                content_type=content_type,
            )
            for filename, content, content_type in image_files
        ]
        self.assertTrue(
            all(response.status_code == 201 for response in responses),
            [response.text for response in responses],
        )
        self.assertEqual(
            [response.json()["file_extension"] for response in responses],
            [".png", ".jpg"],
        )

    def test_storage_rejects_non_server_generated_keys(self) -> None:
        with self.assertRaises(ValueError):
            self.storage.open("../private.pdf")

    def test_terminal_application_prevents_document_changes(self) -> None:
        uploaded = self._upload()
        self._assign_application()
        started = self.client.patch(
            f"/api/v1/scheme-applications/{self.application_id}/status",
            headers=self.officer_headers,
            json={"status": "UNDER_REVIEW", "remark": "Begin final review."},
        )
        self.assertEqual(started.status_code, 200, started.text)
        decided = self.client.patch(
            f"/api/v1/scheme-applications/{self.application_id}/status",
            headers=self.officer_headers,
            json={"status": "APPROVED", "remark": "Application approved."},
        )
        self.assertEqual(decided.status_code, 200, decided.text)

        rejected_withdrawal = self.client.post(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{uploaded.json()['id']}/withdraw",
            headers=self.citizen_headers,
        )
        self.assertEqual(rejected_withdrawal.status_code, 409)
        rejected_upload = self._upload()
        self.assertEqual(rejected_upload.status_code, 409)

    def test_scanner_verdicts_and_safe_error_logging(self) -> None:
        app.dependency_overrides[get_document_scanner] = lambda: FixedScanner(
            ScanVerdict.CLEAN
        )
        clean = self._upload()
        self.assertEqual(clean.status_code, 201, clean.text)
        self.assertEqual(clean.json()["status"], "UPLOADED")
        self.assertEqual(clean.json()["security_scan_status"], "CLEAN")

        app.dependency_overrides[get_document_scanner] = lambda: FixedScanner(
            ScanVerdict.INFECTED
        )
        infected = self._upload(filename="infected.pdf")
        self.assertEqual(infected.status_code, 422)
        self.assertEqual(len(list(self.storage.root.iterdir())), 1)

        app.dependency_overrides[get_document_scanner] = lambda: FailingScanner()
        with self.assertLogs(
            "app.routers.scheme_application_documents",
            level="WARNING",
        ) as captured:
            failed_scan = self._upload(
                filename="private-pii.pdf",
                content=PDF_CONTENT + b"private-pii",
            )
        self.assertEqual(failed_scan.status_code, 201, failed_scan.text)
        self.assertEqual(failed_scan.json()["status"], "PENDING_REVIEW")
        self.assertEqual(failed_scan.json()["security_scan_status"], "ERROR")
        self.assertNotIn("private-pii", "\n".join(captured.output))
        self.assertNotIn("Sensitive scanner output", "\n".join(captured.output))

    def test_admin_document_statistics_activity_and_metadata(self) -> None:
        uploaded = self._upload()
        self._assign_application()
        document_id = uploaded.json()["id"]
        verified = self.client.post(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document_id}/review",
            headers=self.officer_headers,
            json={"status": "VERIFIED"},
        )
        self.assertEqual(verified.status_code, 200, verified.text)

        statistics = self.client.get(
            "/api/v1/scheme-applications/admin/documents/statistics",
            headers=self.admin_headers,
        )
        self.assertEqual(statistics.status_code, 200, statistics.text)
        self.assertEqual(statistics.json()["total_documents"], 1)
        self.assertEqual(statistics.json()["status_counts"]["VERIFIED"], 1)
        self.assertEqual(
            statistics.json()["security_scan_counts"]["NOT_CONFIGURED"],
            1,
        )

        activity = self.client.get(
            "/api/v1/scheme-applications/admin/documents/activity",
            headers=self.admin_headers,
        )
        self.assertEqual(activity.status_code, 200, activity.text)
        self.assertEqual(
            [event["event_type"] for event in activity.json()],
            ["verified", "uploaded"],
        )
        admin_documents = self.client.get(
            "/api/v1/scheme-applications/admin/documents",
            headers=self.admin_headers,
        )
        self.assertEqual(admin_documents.status_code, 200, admin_documents.text)
        self.assertEqual(
            admin_documents.json()[0]["application_reference_number"],
            self.application["reference_number"],
        )
        self.assertNotIn("storage_key", admin_documents.text)

    def test_document_history_is_persisted_without_storage_paths(self) -> None:
        self._assign_application()
        uploaded = self._upload()
        document_id = uploaded.json()["id"]
        self.client.get(
            f"/api/v1/scheme-applications/{self.application_id}/documents/"
            f"{document_id}/download",
            headers=self.citizen_headers,
        )
        with self.session_factory() as db:
            events = list(
                db.scalars(
                    select(SchemeApplicationDocumentHistory)
                    .where(
                        SchemeApplicationDocumentHistory.document_id
                        == document_id
                    )
                    .order_by(SchemeApplicationDocumentHistory.id)
                )
            )
            document = db.get(SchemeApplicationDocument, document_id)
            notifications = list(
                db.scalars(
                    select(Notification).where(
                        Notification.scheme_application_id
                        == self.application_id
                    )
                )
            )
        self.assertEqual(
            [event.event_type for event in events],
            ["uploaded", "downloaded"],
        )
        self.assertTrue(document.storage_key.endswith(".pdf"))
        self.assertTrue(all(item.complaint_id is None for item in notifications))
        self.assertIn(
            "A document was added to an assigned scheme application.",
            [item.message for item in notifications],
        )


if __name__ == "__main__":
    unittest.main()
