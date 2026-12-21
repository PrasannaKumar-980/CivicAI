import unittest
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.database import Base
from app.models import GovernmentScheme, User
from app.routers.schemes import (
    create_scheme,
    deactivate_scheme,
    get_scheme,
    assess_scheme_eligibility,
    get_scheme_history,
    list_schemes,
    search_schemes,
    seed_schemes_endpoint,
    update_scheme,
)
from app.services.scheme_seed import DEFAULT_GOVERNMENT_SCHEMES
from app.routers.users import require_roles
from app.schemas.scheme import (
    SchemeCreate,
    SchemeResponse,
    SchemeUpdate,
    SyntheticEligibilityProfile,
)


class GovernmentSchemeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)
        self.admin = User(
            name="Test Admin",
            email="admin@example.test",
            password_hash="test-hash",
            role="admin",
        )
        self.citizen = User(
            name="Test Citizen",
            email="citizen@example.test",
            password_hash="test-hash",
        )
        self.session.add_all([self.admin, self.citizen])
        self.session.commit()

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def _scheme_input(self, **overrides) -> SchemeCreate:
        values = {
            "name": "Test public benefit",
            "category": "education",
            "description": "Description taken from the listed official source.",
            "eligibility_criteria": "Eligibility as stated by the official source.",
            "required_documents": ["Document listed by the official source"],
            "application_procedure": "Procedure as stated by the official source.",
            "source_url": "https://gov.example.test/schemes/test",
            "last_verified_at": datetime.now(timezone.utc).date(),
        }
        values.update(overrides)
        return SchemeCreate(**values)

    def test_public_discovery_search_and_verification_labels(self) -> None:
        current = create_scheme(self._scheme_input(), self.session, self.admin)
        create_scheme(
            self._scheme_input(
                name="Older scheme",
                category="health",
                last_verified_at=datetime.now(timezone.utc).date()
                - timedelta(days=181),
            ),
            self.session,
            self.admin,
        )
        create_scheme(
            self._scheme_input(name="Unverified scheme", last_verified_at=None),
            self.session,
            self.admin,
        )

        self.assertEqual([item.name for item in list_schemes(None, 0, 50, self.session)], [
            "Older scheme",
            "Test public benefit",
            "Unverified scheme",
        ])
        self.assertEqual(
            [item.name for item in search_schemes("benefit", None, 0, 50, self.session)],
            ["Test public benefit"],
        )
        self.assertEqual(
            [item.name for item in search_schemes(None, "health", 0, 50, self.session)],
            ["Older scheme"],
        )
        response = SchemeResponse.model_validate(current)
        self.assertEqual(response.verification_status, "verified")
        stale = self.session.query(GovernmentScheme).filter_by(name="Older scheme").one()
        self.assertEqual(SchemeResponse.model_validate(stale).verification_status, "outdated")
        unverified = (
            self.session.query(GovernmentScheme)
            .filter_by(name="Unverified scheme")
            .one()
        )
        self.assertEqual(
            SchemeResponse.model_validate(unverified).verification_status,
            "unverified",
        )

    def test_scheme_crud_is_admin_only_and_delete_deactivates(self) -> None:
        with self.assertRaises(HTTPException) as raised:
            require_roles("admin")(self.citizen)
        self.assertEqual(raised.exception.status_code, 403)

        scheme = create_scheme(self._scheme_input(), self.session, self.admin)
        update_data = SchemeUpdate(
            **self._scheme_input(
                name="Updated benefit",
                last_verified_at=None,
            ).model_dump(),
            is_active=True,
        )
        updated = update_scheme(scheme.id, update_data, self.session, self.admin)
        self.assertEqual(updated.name, "Updated benefit")
        self.assertIsNone(updated.last_verified_at)

        result = deactivate_scheme(scheme.id, self.session, self.admin)
        self.assertEqual(result.status_code, 204)
        self.assertEqual(list_schemes(None, 0, 50, self.session), [])
        with self.assertRaises(HTTPException) as not_found:
            get_scheme(scheme.id, self.session)
        self.assertEqual(not_found.exception.status_code, 404)

    def test_synthetic_eligibility_assessment_is_transparent_and_disclaimers(self) -> None:
        scheme = create_scheme(
            self._scheme_input(
                eligibility_rules={
                    "min_age": 18,
                    "max_age": 60,
                    "max_annual_income": 300000,
                    "allowed_states": ["Sample State"],
                }
            ),
            self.session,
            self.admin,
        )
        profile = SyntheticEligibilityProfile(
            age=30,
            annual_income=250000,
            state="Sample State",
            is_synthetic=True,
        )
        result = assess_scheme_eligibility(
            scheme.id,
            profile,
            self.session,
            self.citizen,
        )
        self.assertEqual(result.assessment, "potential_match")
        self.assertIn("Minimum age", result.matched_criteria)
        self.assertIn("Official verification", result.disclaimer)

        nonmatch = assess_scheme_eligibility(
            scheme.id,
            SyntheticEligibilityProfile(
                age=17,
                annual_income=400000,
                state="Other State",
                is_synthetic=True,
            ),
            self.session,
            self.citizen,
        )
        self.assertEqual(nonmatch.assessment, "not_match")
        self.assertIn("Minimum age", nonmatch.missing_criteria)
        self.assertIn("Income limit", nonmatch.missing_criteria)

    def test_scheme_updates_are_audited_and_history_is_admin_only(self) -> None:
        scheme = create_scheme(self._scheme_input(), self.session, self.admin)
        update = SchemeUpdate(
            **self._scheme_input(
                name="Audited benefit",
                eligibility_rules={"min_age": 21},
            ).model_dump(),
            is_active=True,
        )
        updated = update_scheme(
            scheme.id,
            update,
            self.session,
            self.admin,
        )
        history = get_scheme_history(
            scheme.id,
            self.session,
            self.admin,
        )
        self.assertEqual(updated.eligibility_rules, {"min_age": 21})
        self.assertEqual([item.action for item in history], ["create", "update"])
        with self.assertRaises(HTTPException) as raised:
            get_scheme_history(
                scheme.id,
                self.session,
                self.citizen,
            )
        self.assertEqual(raised.exception.status_code, 403)

    def test_verification_date_boundaries_and_https_validation(self) -> None:
        today = datetime.now(timezone.utc).date()
        scheme = GovernmentScheme(
            id=1,
            name="Test",
            category="test",
            description="Test description",
            eligibility_criteria="Test criteria",
            required_documents=[],
            application_procedure="Test procedure",
            source_url="https://gov.example.test/test",
            last_verified_at=today - timedelta(days=180),
            is_active=True,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc),
        )
        self.assertEqual(SchemeResponse.model_validate(scheme).verification_status, "verified")
        scheme.last_verified_at = today - timedelta(days=181)
        self.assertEqual(SchemeResponse.model_validate(scheme).verification_status, "outdated")
        with self.assertRaises(ValueError):
            self._scheme_input(source_url="http://gov.example.test/schemes/test")

    def test_seed_default_schemes_is_idempotent(self) -> None:
        seeded = seed_schemes_endpoint(self.session, self.admin)
        self.assertEqual(len(seeded), len(DEFAULT_GOVERNMENT_SCHEMES))
        second_run = seed_schemes_endpoint(self.session, self.admin)
        self.assertEqual(second_run, [])
        all_schemes = list_schemes(None, 0, 100, self.session)
        self.assertEqual(len(all_schemes), len(DEFAULT_GOVERNMENT_SCHEMES))


if __name__ == "__main__":
    unittest.main()
