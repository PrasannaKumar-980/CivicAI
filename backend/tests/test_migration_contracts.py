import unittest
from pathlib import Path

from app.core.database import Base
from app.models import (
    Complaint,
    ComplaintAction,
    ComplaintHistory,
    Department,
    DepartmentUpdateHistory,
    GovernmentScheme,
    GovernmentService,
    GovernmentServiceUpdateHistory,
    Notification,
    SchemeUpdateHistory,
    SchemeApplication,
    SchemeApplicationDocument,
    SchemeApplicationDocumentHistory,
    SchemeApplicationHistory,
    ServiceRequest,
    ServiceRequestDocument,
    ServiceRequestHistory,
)


BACKEND_ROOT = Path(__file__).resolve().parents[1]


class MigrationContractTests(unittest.TestCase):
    def test_day5_migration_matches_complaint_models(self) -> None:
        migration = (
            BACKEND_ROOT / "migrations" / "day5_grievances.sql"
        ).read_text(encoding="utf-8")
        normalized = migration.lower()

        complaint_columns = {
            column.name for column in Base.metadata.tables["complaints"].columns
        }
        required_complaint_columns = {
            "tracking_number",
            "recommended_department_id",
            "assigned_officer_id",
            "updated_at",
        }
        self.assertTrue(required_complaint_columns.issubset(complaint_columns))
        for column_name in required_complaint_columns:
            self.assertIn(column_name, normalized)

        history_columns = {
            column.name
            for column in Base.metadata.tables["complaint_history"].columns
        }
        self.assertTrue(
            {
                "complaint_id",
                "from_status",
                "to_status",
                "changed_by_user_id",
                "created_at",
            }.issubset(history_columns)
        )
        self.assertIn("create table if not exists complaint_history", normalized)
        self.assertIn("insert into complaint_history", normalized)

    def test_day6_migration_matches_government_scheme_model(self) -> None:
        migration = (
            BACKEND_ROOT / "migrations" / "day6_schemes.sql"
        ).read_text(encoding="utf-8")
        normalized = migration.lower()

        scheme_columns = {
            column.name
            for column in Base.metadata.tables["government_schemes"].columns
        }
        required_scheme_columns = {
            "name",
            "category",
            "description",
            "eligibility_criteria",
            "required_documents",
            "application_procedure",
            "source_url",
            "last_verified_at",
            "is_active",
            "created_at",
            "updated_at",
        }
        self.assertTrue(required_scheme_columns.issubset(scheme_columns))
        for column_name in required_scheme_columns:
            self.assertIn(column_name, normalized)

        self.assertIn(
            "create table if not exists government_schemes", normalized
        )
        self.assertIn("required_documents json not null default", normalized)

    def test_migrations_use_idempotent_postgresql_statements(self) -> None:
        day5 = (
            BACKEND_ROOT / "migrations" / "day5_grievances.sql"
        ).read_text(encoding="utf-8").lower()
        day6 = (
            BACKEND_ROOT / "migrations" / "day6_schemes.sql"
        ).read_text(encoding="utf-8").lower()

        self.assertIn("alter table complaints", day5)
        self.assertIn("add column if not exists", day5)
        self.assertIn("create unique index if not exists", day5)
        self.assertIn("create table if not exists complaint_history", day5)
        self.assertIn("create table if not exists government_schemes", day6)
        self.assertIn("create index if not exists", day6)

    def test_day14_migration_matches_scheme_eligibility_models(self) -> None:
        migration = (
            BACKEND_ROOT / "migrations" / "day14_scheme_eligibility.sql"
        ).read_text(encoding="utf-8")
        normalized = migration.lower()
        scheme_columns = {
            column.name
            for column in Base.metadata.tables["government_schemes"].columns
        }
        history_columns = {
            column.name
            for column in Base.metadata.tables["scheme_update_history"].columns
        }
        self.assertIn("eligibility_rules", scheme_columns)
        self.assertTrue(
            {
                "scheme_id",
                "changed_by_user_id",
                "action",
                "snapshot",
                "created_at",
            }.issubset(history_columns)
        )
        self.assertIn("alter table government_schemes", normalized)
        self.assertIn("eligibility_rules", normalized)
        self.assertIn(
            "create table if not exists scheme_update_history",
            normalized,
        )

    def test_day12_migration_matches_notification_model(self) -> None:
        migration = (
            BACKEND_ROOT / "migrations" / "day12_notifications.sql"
        ).read_text(encoding="utf-8")
        normalized = migration.lower()
        notification_columns = {
            column.name
            for column in Base.metadata.tables["notifications"].columns
        }
        required = {
            "user_id",
            "complaint_id",
            "event_key",
            "title",
            "message",
            "is_read",
            "created_at",
        }
        self.assertTrue(required.issubset(notification_columns))
        self.assertIn("create table if not exists notifications", normalized)
        self.assertIn("uq_notifications_event_key", normalized)
        self.assertIn("create unique index", normalized)

    def test_day13_migration_matches_officer_workflow_models(self) -> None:
        migration = (
            BACKEND_ROOT / "migrations" / "day13_officer_workflow.sql"
        ).read_text(encoding="utf-8")
        normalized = migration.lower()

        self.assertIn("department_id", {
            column.name for column in Base.metadata.tables["users"].columns
        })
        self.assertIn("resolution_note", {
            column.name for column in Base.metadata.tables["complaints"].columns
        })
        action_columns = {
            column.name
            for column in Base.metadata.tables["complaint_actions"].columns
        }
        self.assertTrue(
            {
                "complaint_id",
                "officer_id",
                "action_type",
                "from_status",
                "to_status",
                "remark",
                "created_at",
            }.issubset(action_columns)
        )
        self.assertIn("alter table users", normalized)
        self.assertIn("alter table complaints", normalized)
        self.assertIn("create table if not exists complaint_actions", normalized)

    def test_day16_migration_matches_service_directory_models(self) -> None:
        migration = (
            BACKEND_ROOT / "migrations" / "day16_service_directory.sql"
        ).read_text(encoding="utf-8").lower()
        department_columns = {
            column.name for column in Base.metadata.tables["departments"].columns
        }
        service_columns = {
            column.name
            for column in Base.metadata.tables["government_services"].columns
        }
        department_history_columns = {
            column.name
            for column in Base.metadata.tables["department_update_history"].columns
        }
        service_history_columns = {
            column.name
            for column in Base.metadata.tables[
                "government_service_update_history"
            ].columns
        }
        self.assertIn("is_active", department_columns)
        self.assertIn("updated_at", department_columns)
        self.assertTrue(
            {
                "department_id",
                "name",
                "category",
                "description",
                "eligibility_information",
                "required_documents",
                "application_procedure",
                "source_url",
                "is_active",
                "created_at",
                "updated_at",
            }.issubset(service_columns)
        )
        self.assertTrue(
            {
                "department_id",
                "changed_by_user_id",
                "action",
                "snapshot",
                "created_at",
            }.issubset(department_history_columns)
        )
        self.assertTrue(
            {
                "service_id",
                "changed_by_user_id",
                "action",
                "snapshot",
                "created_at",
            }.issubset(service_history_columns)
        )
        self.assertIn(
            "alter table departments", migration
        )
        self.assertIn(
            "add column if not exists is_active", migration
        )
        self.assertIn(
            "create table if not exists government_services", migration
        )
        self.assertIn(
            "create table if not exists department_update_history", migration
        )
        self.assertIn(
            "create table if not exists government_service_update_history",
            migration,
        )

    def test_day17_migration_matches_scheme_application_models(self) -> None:
        migration = (
            BACKEND_ROOT / "migrations" / "day17_scheme_application_tracking.sql"
        ).read_text(encoding="utf-8").lower()
        application_columns = {
            column.name
            for column in Base.metadata.tables["scheme_applications"].columns
        }
        history_columns = {
            column.name
            for column in Base.metadata.tables["scheme_application_history"].columns
        }
        notification_columns = {
            column.name for column in Base.metadata.tables["notifications"].columns
        }
        self.assertTrue(
            {
                "reference_number",
                "citizen_user_id",
                "scheme_id",
                "assigned_officer_id",
                "status",
                "submitted_at",
                "created_at",
                "updated_at",
            }.issubset(application_columns)
        )
        self.assertTrue(
            {
                "application_id",
                "event_type",
                "from_status",
                "to_status",
                "changed_by_user_id",
                "public_message",
                "internal_remark",
                "created_at",
            }.issubset(history_columns)
        )
        self.assertIn("scheme_application_id", notification_columns)
        self.assertTrue(
            Base.metadata.tables["notifications"].columns["complaint_id"].nullable
        )
        self.assertIn("create table if not exists scheme_applications", migration)
        self.assertIn(
            "create table if not exists scheme_application_history", migration
        )
        self.assertIn("alter column complaint_id drop not null", migration)
        self.assertIn("add column if not exists scheme_application_id", migration)
        self.assertIn("ck_notifications_single_subject", migration)
        self.assertEqual(SchemeApplication.__tablename__, "scheme_applications")
        self.assertEqual(
            SchemeApplicationHistory.__tablename__, "scheme_application_history"
        )

    def test_day18_migration_matches_private_document_models(self) -> None:
        migration = (
            BACKEND_ROOT / "migrations" / "day18_document_management.sql"
        ).read_text(encoding="utf-8").lower()
        document_columns = {
            column.name
            for column in Base.metadata.tables[
                "scheme_application_documents"
            ].columns
        }
        history_columns = {
            column.name
            for column in Base.metadata.tables[
                "scheme_application_document_history"
            ].columns
        }
        self.assertTrue(
            {
                "application_id",
                "uploaded_by_user_id",
                "replaces_document_id",
                "storage_key",
                "document_type",
                "file_extension",
                "mime_type",
                "size_bytes",
                "status",
                "security_scan_status",
                "review_remark",
                "reviewed_by_user_id",
                "created_at",
                "updated_at",
            }.issubset(document_columns)
        )
        self.assertTrue(
            {
                "document_id",
                "actor_user_id",
                "event_type",
                "from_status",
                "to_status",
                "related_document_id",
                "remark",
                "created_at",
            }.issubset(history_columns)
        )
        self.assertIn(
            "create table if not exists scheme_application_documents",
            migration,
        )
        self.assertIn(
            "create table if not exists scheme_application_document_history",
            migration,
        )
        self.assertIn("ck_scheme_application_documents_status", migration)
        self.assertIn("ck_scheme_application_documents_scan_status", migration)
        self.assertIn("ck_scheme_application_documents_positive_size", migration)
        self.assertIn(
            "ck_scheme_application_document_history_event_type",
            migration,
        )
        self.assertIn("unique (replaces_document_id)", migration)
        self.assertIn("on delete cascade", migration)
        self.assertEqual(
            SchemeApplicationDocument.__tablename__,
            "scheme_application_documents",
        )
        self.assertEqual(
            SchemeApplicationDocumentHistory.__tablename__,
            "scheme_application_document_history",
        )

    def test_day19_migration_matches_service_request_models(self) -> None:
        migration = (
            BACKEND_ROOT / "migrations" / "day19_service_request_management.sql"
        ).read_text(encoding="utf-8").lower()
        request_columns = {
            column.name
            for column in Base.metadata.tables["service_requests"].columns
        }
        history_columns = {
            column.name
            for column in Base.metadata.tables["service_request_history"].columns
        }
        document_columns = {
            column.name
            for column in Base.metadata.tables["service_request_documents"].columns
        }
        notification_columns = {
            column.name
            for column in Base.metadata.tables["notifications"].columns
        }

        self.assertTrue(
            {
                "reference_number",
                "citizen_user_id",
                "service_id",
                "department_id",
                "assigned_officer_id",
                "status",
                "request_details",
                "required_documents",
                "due_at",
                "submitted_at",
            }.issubset(request_columns)
        )
        self.assertTrue(
            {
                "service_request_id",
                "changed_by_user_id",
                "event_type",
                "from_status",
                "to_status",
                "public_message",
                "internal_remark",
                "related_document_id",
            }.issubset(history_columns)
        )
        self.assertTrue(
            {
                "service_request_id",
                "uploaded_by_user_id",
                "storage_key",
                "document_type",
                "file_extension",
                "mime_type",
                "size_bytes",
                "security_scan_status",
            }.issubset(document_columns)
        )
        self.assertIn("service_request_id", notification_columns)
        self.assertIn("create table if not exists service_requests", migration)
        self.assertIn("create table if not exists service_request_history", migration)
        self.assertIn("create table if not exists service_request_documents", migration)
        self.assertIn("add column if not exists service_request_id", migration)
        self.assertIn("drop constraint if exists ck_notifications_single_subject", migration)
        self.assertIn("ck_service_requests_status", migration)
        self.assertIn("ck_service_request_documents_positive_size", migration)
        self.assertEqual(ServiceRequest.__tablename__, "service_requests")
        self.assertEqual(ServiceRequestHistory.__tablename__, "service_request_history")
        self.assertEqual(
            ServiceRequestDocument.__tablename__, "service_request_documents"
        )


if __name__ == "__main__":
    unittest.main()
