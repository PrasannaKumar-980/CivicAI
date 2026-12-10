import unittest

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import Complaint, Department, User


class ModelCrudTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite+pysqlite:///:memory:")

        @event.listens_for(self.engine, "connect")
        def enable_foreign_keys(connection, _record) -> None:
            cursor = connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def test_complaint_crud_and_relationships(self) -> None:
        user = User(
            name="Test Citizen",
            email="citizen@example.test",
            password_hash="test-hash",
        )
        department = Department(
            department_name="Municipal Administration",
            description="Handles municipal public services",
        )
        complaint = Complaint(
            user=user,
            department=department,
            title="Water supply issue",
            description="Water supply is unavailable.",
            category="water_supply",
        )

        self.session.add(complaint)
        self.session.commit()

        saved = self.session.get(Complaint, complaint.id)
        self.assertIsNotNone(saved)
        assert saved is not None
        self.assertEqual(saved.user.name, "Test Citizen")
        self.assertEqual(saved.department.department_name, "Municipal Administration")
        self.assertIn(saved, user.complaints)
        self.assertEqual(saved.priority, "medium")
        self.assertEqual(saved.status, "pending")
        self.assertEqual(user.role, "citizen")
        self.assertTrue(user.is_active)

    def test_complaint_can_be_unassigned(self) -> None:
        user = User(
            name="Another Citizen",
            email="another@example.test",
            password_hash="test-hash",
        )
        complaint = Complaint(
            user=user,
            title="Unassigned complaint",
            description="Awaiting department review.",
        )

        self.session.add(complaint)
        self.session.commit()

        self.assertIsNone(self.session.get(Complaint, complaint.id).department)
