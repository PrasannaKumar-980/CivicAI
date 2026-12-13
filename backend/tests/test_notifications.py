import unittest

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import Complaint, Notification, User
from app.services.notification_service import create_status_notification


class NotificationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.citizen = User(
            name="Notification Citizen",
            email="notification-citizen@example.test",
            password_hash="test-hash",
        )
        self.session.add(self.citizen)
        self.session.flush()
        self.complaint = Complaint(
            user_id=self.citizen.id,
            title="Notification test",
            description="A fictional notification test.",
            status="pending",
        )
        self.session.add(self.complaint)
        self.session.flush()

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def test_status_notification_is_created_once_for_event_key(self) -> None:
        event_key = f"complaint:{self.complaint.id}:history:1:status"
        first = create_status_notification(
            self.session,
            complaint_id=self.complaint.id,
            citizen_user_id=self.citizen.id,
            event_key=event_key,
            title="Complaint status updated",
            message="Your complaint status changed to in progress.",
        )
        second = create_status_notification(
            self.session,
            complaint_id=self.complaint.id,
            citizen_user_id=self.citizen.id,
            event_key=event_key,
            title="Complaint status updated",
            message="Duplicate event.",
        )
        self.session.commit()

        self.assertIsNotNone(first)
        self.assertIsNone(second)
        saved = self.session.get(Notification, first.id)
        self.assertIsNotNone(saved)
        assert saved is not None
        self.assertFalse(saved.is_read)
        self.assertEqual(saved.user_id, self.citizen.id)
        self.assertEqual(saved.complaint_id, self.complaint.id)

    def test_notification_belongs_to_database_user_and_complainant(self) -> None:
        notification = Notification(
            user_id=self.citizen.id,
            complaint_id=self.complaint.id,
            event_key=f"complaint:{self.complaint.id}:history:2:submitted",
            title="Complaint submitted",
            message="Your complaint was submitted.",
            is_read=False,
        )
        self.session.add(notification)
        self.session.commit()

        saved = self.session.get(Notification, notification.id)
        assert saved is not None
        self.assertEqual(saved.user.id, self.citizen.id)
        self.assertEqual(saved.complaint.user_id, self.citizen.id)


if __name__ == "__main__":
    unittest.main()
