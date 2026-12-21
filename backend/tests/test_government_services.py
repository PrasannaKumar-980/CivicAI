import unittest

from pydantic import ValidationError
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import Department, GovernmentService, User
from app.routers.government_services import list_services
from app.schemas.government_service import DepartmentCreate, ServiceCreate
from app.services.service_seed import (
    DEFAULT_DEPARTMENTS,
    DEFAULT_GOVERNMENT_SERVICES,
    seed_default_services,
)


class GovernmentServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.citizen = User(
            name="Service Directory Citizen",
            email="service-directory@example.test",
            password_hash="test-hash",
        )
        self.active_department = Department(
            department_name="Water Resources",
            description="Public water programs.",
        )
        self.inactive_department = Department(
            department_name="Closed Department",
            description="Inactive department.",
            is_active=False,
        )
        self.session.add_all(
            [self.citizen, self.active_department, self.inactive_department]
        )
        self.session.flush()
        self.active_service = GovernmentService(
            department_id=self.active_department.id,
            name="Water Connection",
            category="Water",
            description="Household water connection guidance.",
            eligibility_information="Residents may apply.",
            required_documents=["Proof of residence"],
            application_procedure="Apply at the official portal.",
            source_url="https://services.gov.example/water",
            is_active=True,
        )
        self.inactive_service = GovernmentService(
            department_id=self.active_department.id,
            name="Archived Water Service",
            category="Water",
            description="Archived service information.",
            eligibility_information="Not currently available.",
            required_documents=[],
            application_procedure="Not available.",
            source_url="https://services.gov.example/archived",
            is_active=False,
        )
        self.service_from_inactive_department = GovernmentService(
            department_id=self.inactive_department.id,
            name="Closed Department Service",
            category="Other",
            description="Must not be shown in the public directory.",
            eligibility_information="Not available.",
            required_documents=[],
            application_procedure="Not available.",
            source_url="https://services.gov.example/closed",
            is_active=True,
        )
        self.session.add_all(
            [
                self.active_service,
                self.inactive_service,
                self.service_from_inactive_department,
            ]
        )
        self.session.commit()

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def test_public_service_query_excludes_inactive_catalog_entries(self) -> None:
        result = list_services(
            q="water",
            category="Water",
            department_id=self.active_department.id,
            offset=0,
            limit=50,
            db=self.session,
            _current_user=self.citizen,
        )
        self.assertEqual(
            [service.id for service in result],
            [self.active_service.id],
        )

    def test_department_and_service_input_validation(self) -> None:
        department = DepartmentCreate(
            department_name="  Public Works ",
            description="  Maintains public infrastructure. ",
        )
        self.assertEqual(department.department_name, "Public Works")
        self.assertEqual(department.description, "Maintains public infrastructure.")

        payload = {
            "department_id": 1,
            "name": "  Permit Assistance ",
            "category": "  Permits ",
            "description": "Help residents with permits.",
            "eligibility_information": "Eligibility is stated by the official source.",
            "required_documents": [" Identity document "],
            "application_procedure": "Follow the official application instructions.",
            "source_url": "https://services.gov.example/permits",
        }
        service = ServiceCreate(**payload)
        self.assertEqual(service.name, "Permit Assistance")
        self.assertEqual(service.required_documents, ["Identity document"])

        with self.assertRaises(ValidationError):
            DepartmentCreate(department_name="  ")
        with self.assertRaises(ValidationError):
            ServiceCreate(**{**payload, "source_url": "http://example.test"})
        with self.assertRaises(ValidationError):
            ServiceCreate(**{**payload, "required_documents": ["  "]})

    def test_seed_default_services_is_idempotent(self) -> None:
        departments, services = seed_default_services(self.session)
        self.assertEqual(len(departments), len(DEFAULT_DEPARTMENTS))
        self.assertEqual(len(services), len(DEFAULT_GOVERNMENT_SERVICES))

        second_departments, second_services = seed_default_services(self.session)
        self.assertEqual(second_departments, [])
        self.assertEqual(second_services, [])

        visible = list_services(
            q=None,
            category=None,
            department_id=None,
            offset=0,
            limit=100,
            db=self.session,
            _current_user=self.citizen,
        )
        self.assertEqual(len(visible), len(DEFAULT_GOVERNMENT_SERVICES) + 1)


if __name__ == "__main__":
    unittest.main()
