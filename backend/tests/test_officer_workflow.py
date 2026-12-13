import unittest

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import Complaint, Department, User
from app.routers.complaints import (
    STATUS_TRANSITIONS,
    assign_complaint,
    get_complaint,
    get_complaint_actions,
    get_complaint_history,
    track_complaint,
    update_complaint_status,
)
from app.schemas.grievance import GrievanceAssignment, GrievanceStatusUpdate


class OfficerWorkflowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.department = Department(
            department_name="Public Works Department",
            description="Road and infrastructure",
        )
        self.other_department = Department(
            department_name="Water Resources Department",
            description="Water services",
        )
        self.citizen = User(
            name="Citizen",
            email="workflow-citizen@example.test",
            password_hash="test-hash",
            role="citizen",
        )
        self.officer = User(
            name="Officer",
            email="workflow-officer@example.test",
            password_hash="test-hash",
            role="officer",
            department=self.department,
        )
        self.other_officer = User(
            name="Other Officer",
            email="other-officer@example.test",
            password_hash="test-hash",
            role="officer",
            department=self.other_department,
        )
        self.admin = User(
            name="Admin",
            email="workflow-admin@example.test",
            password_hash="test-hash",
            role="admin",
        )
        self.session.add_all(
            [
                self.department,
                self.other_department,
                self.citizen,
                self.officer,
                self.other_officer,
                self.admin,
            ]
        )
        self.session.flush()
        self.complaint = Complaint(
            user_id=self.citizen.id,
            title="Workflow test",
            description="A fictional workflow test.",
            status="pending",
        )
        self.session.add(self.complaint)
        self.session.commit()

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def test_assignment_is_department_scoped_and_audited(self) -> None:
        self.complaint.recommended_department_id = self.department.id
        self.session.commit()

        assigned = assign_complaint(
            self.complaint.id,
            GrievanceAssignment(
                department_id=self.department.id,
                officer_id=self.officer.id,
                remark="Assigned for investigation",
            ),
            self.session,
            self.officer,
        )
        self.assertEqual(assigned.department_id, self.department.id)
        self.assertEqual(assigned.assigned_officer_id, self.officer.id)

        with self.assertRaises(HTTPException) as wrong_department:
            assign_complaint(
                self.complaint.id,
                GrievanceAssignment(
                    department_id=self.other_department.id,
                    officer_id=self.other_officer.id,
                ),
                self.session,
                self.officer,
            )
        self.assertEqual(wrong_department.exception.status_code, 403)

    def test_unassigned_complaints_are_visible_only_to_recommended_department(self) -> None:
        self.complaint.recommended_department_id = self.department.id
        self.session.commit()

        self.assertEqual(
            get_complaint(self.complaint.id, self.session, self.officer).id,
            self.complaint.id,
        )
        with self.assertRaises(HTTPException) as other_department_detail:
            get_complaint(
                self.complaint.id, self.session, self.other_officer
            )
        self.assertEqual(other_department_detail.exception.status_code, 403)
        with self.assertRaises(HTTPException) as other_department_tracking:
            track_complaint(
                self.complaint.tracking_number,
                self.session,
                self.other_officer,
            )
        self.assertEqual(other_department_tracking.exception.status_code, 403)

        with self.assertRaises(HTTPException) as other_department_history:
            get_complaint_history(
                self.complaint.id, self.session, self.other_officer
            )
        self.assertEqual(other_department_history.exception.status_code, 403)

        with self.assertRaises(HTTPException) as other_department_actions:
            get_complaint_actions(
                self.complaint.id, self.session, self.other_officer
            )
        self.assertEqual(other_department_actions.exception.status_code, 403)

        with self.assertRaises(HTTPException) as other_department_workflow:
            update_complaint_status(
                self.complaint.id,
                GrievanceStatusUpdate(status="under_review"),
                self.session,
                self.other_officer,
            )
        self.assertEqual(other_department_workflow.exception.status_code, 403)

    def test_invalid_officer_assignment_is_rejected(self) -> None:
        with self.assertRaises(HTTPException) as invalid:
            assign_complaint(
                self.complaint.id,
                GrievanceAssignment(
                    department_id=self.department.id,
                    officer_id=self.other_officer.id,
                ),
                self.session,
                self.admin,
            )
        self.assertEqual(invalid.exception.status_code, 400)

    def test_status_transition_validation_and_resolution_note(self) -> None:
        self.complaint.department_id = self.department.id
        self.session.commit()

        in_progress = update_complaint_status(
            self.complaint.id,
            GrievanceStatusUpdate(status="in_progress", remark="Investigation started"),
            self.session,
            self.officer,
        )
        self.assertEqual(in_progress.status, "in_progress")

        with self.assertRaises(HTTPException) as missing_note:
            update_complaint_status(
                self.complaint.id,
                GrievanceStatusUpdate(status="resolved"),
                self.session,
                self.officer,
            )
        self.assertEqual(missing_note.exception.status_code, 422)

        resolved = update_complaint_status(
            self.complaint.id,
            GrievanceStatusUpdate(
                status="resolved",
                resolution_note="The road issue was inspected and repaired.",
            ),
            self.session,
            self.officer,
        )
        self.assertEqual(resolved.status, "resolved")
        self.assertIn("repaired", resolved.resolution_note)

        with self.assertRaises(HTTPException) as invalid_reopen:
            update_complaint_status(
                self.complaint.id,
                GrievanceStatusUpdate(status="pending"),
                self.session,
                self.officer,
            )
        self.assertEqual(invalid_reopen.exception.status_code, 409)

    def test_transition_table_is_allowlisted(self) -> None:
        self.assertIn("under_review", STATUS_TRANSITIONS["pending"])
        self.assertIn("resolved", STATUS_TRANSITIONS["in_progress"])
        self.assertEqual(STATUS_TRANSITIONS["closed"], set())


if __name__ == "__main__":
    unittest.main()
