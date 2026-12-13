import unittest

from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import Complaint, ComplaintHistory, Department, User
from app.routers.complaints import (
    get_complaint,
    get_complaint_history,
    list_complaints,
    submit_complaint,
    track_complaint,
    update_complaint_status,
)
from app.routers.users import require_roles
from app.schemas.grievance import (
    GrievanceCreate,
    GrievanceResponse,
    GrievanceStatusUpdate,
)
from app.services.grievance_service import classify_grievance


class ComplaintTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.citizen = User(
            name="Test Citizen",
            email="citizen@example.test",
            password_hash="test-hash",
        )
        self.other_citizen = User(
            name="Other Citizen",
            email="other@example.test",
            password_hash="test-hash",
        )
        self.water_department = Department(department_name="Water Supply")
        self.officer = User(
            name="Test Officer",
            email="officer@example.test",
            password_hash="test-hash",
            role="officer",
            department=self.water_department,
        )
        self.session.add_all(
            [self.citizen, self.other_citizen, self.officer, self.water_department]
        )
        self.session.commit()

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def _create_complaint(self, user: User | None = None) -> Complaint:
        complaint = submit_complaint(
            GrievanceCreate(
                title="Water supply outage",
                description="There is no water from the pipeline on our street.",
            ),
            self.session,
            user or self.citizen,
        )
        return complaint

    def test_submit_assigns_tracking_and_recommendation_without_approval(self) -> None:
        complaint = self._create_complaint()

        self.assertTrue(complaint.tracking_number.startswith("CIV-"))
        self.assertEqual(complaint.category, "water_supply")
        self.assertEqual(complaint.priority, "high")
        self.assertEqual(complaint.recommended_department, self.water_department)
        self.assertIsNone(complaint.department_id)
        response = GrievanceResponse.model_validate(complaint)
        self.assertEqual(response.tracking_number, complaint.tracking_number)
        self.assertIsNone(response.department)
        self.assertEqual(
            response.recommended_department.department_name, "Water Supply"
        )
        history = list(
            self.session.scalars(
                select(ComplaintHistory).where(
                    ComplaintHistory.complaint_id == complaint.id
                )
            )
        )
        self.assertEqual(len(history), 1)
        self.assertIsNone(history[0].from_status)
        self.assertEqual(history[0].to_status, "pending")
        self.assertEqual(history[0].changed_by_user_id, self.citizen.id)

    def test_citizens_can_only_list_or_track_their_own_complaints(self) -> None:
        own_complaint = self._create_complaint()
        other_complaint = self._create_complaint(self.other_citizen)

        self.assertEqual(
            [item.id for item in list_complaints(self.session, self.citizen)],
            [own_complaint.id],
        )
        with self.assertRaises(HTTPException) as details_error:
            get_complaint(other_complaint.id, self.session, self.citizen)
        self.assertEqual(details_error.exception.status_code, 404)
        with self.assertRaises(HTTPException) as tracking_error:
            track_complaint(
                other_complaint.tracking_number, self.session, self.citizen
            )
        self.assertEqual(tracking_error.exception.status_code, 404)
        self.assertEqual(
            track_complaint(
                own_complaint.tracking_number, self.session, self.citizen
            ).id,
            own_complaint.id,
        )

    def test_officer_status_change_is_audited_and_citizen_cannot_change_status(self) -> None:
        complaint = self._create_complaint()
        with self.assertRaises(HTTPException) as raised:
            require_roles("officer", "admin")(self.citizen)
        self.assertEqual(raised.exception.status_code, 403)

        updated = update_complaint_status(
            complaint.id,
            GrievanceStatusUpdate(status="in_progress"),
            self.session,
            self.officer,
        )
        self.assertEqual(updated.status, "in_progress")
        self.assertIsNone(updated.department_id)
        history = get_complaint_history(complaint.id, self.session, self.citizen)
        self.assertEqual(
            [entry.to_status for entry in history], ["pending", "in_progress"]
        )
        self.assertEqual(history[1].from_status, "pending")
        self.assertEqual(history[1].changed_by_user_id, self.officer.id)

    def test_local_classifier_selects_priority_and_known_department(self) -> None:
        result = classify_grievance(
            "Urgent water emergency",
            "A pipe burst and flooding is causing a life-threatening hazard.",
            [self.water_department],
        )
        self.assertEqual(result.category, "water_supply")
        self.assertEqual(result.priority, "urgent")
        self.assertEqual(result.recommended_department, self.water_department)
        other = classify_grievance("General request", "Please help us.", [])
        self.assertIsNone(other.recommended_department)


if __name__ == "__main__":
    unittest.main()
