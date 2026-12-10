import unittest
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import Base
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User
from app.routers.users import get_current_user, require_roles
from app.services.auth_service import authenticate_user, register_user


class AuthTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = create_engine("sqlite+pysqlite:///:memory:")
        Base.metadata.create_all(self.engine)
        self.session = Session(self.engine)

    def tearDown(self) -> None:
        self.session.close()
        self.engine.dispose()

    def test_password_hash_and_registration_are_safe(self) -> None:
        user = register_user(
            self.session,
            "Test Citizen",
            " CITIZEN@example.test ",
            "Correct horse battery staple",
        )
        self.assertIsNotNone(user)
        assert user is not None
        self.assertEqual(user.email, "citizen@example.test")
        self.assertEqual(user.role, "citizen")
        self.assertNotEqual(user.password_hash, "Correct horse battery staple")
        self.assertTrue(verify_password("Correct horse battery staple", user.password_hash))
        self.assertFalse(verify_password("wrong password", user.password_hash))
        self.assertIsNone(
            register_user(
                self.session,
                "Another Citizen",
                "citizen@example.test",
                "Another secure password",
            )
        )

    def test_authentication_and_database_backed_role_checks(self) -> None:
        user = register_user(
            self.session,
            "Test Citizen",
            "citizen@example.test",
            "Correct horse battery staple",
        )
        assert user is not None
        self.assertEqual(
            authenticate_user(
                self.session,
                "CITIZEN@example.test",
                "Correct horse battery staple",
            ),
            user,
        )
        self.assertIsNone(
            authenticate_user(self.session, "citizen@example.test", "wrong password")
        )

        token_with_forged_role = jwt.encode(
            {
                "sub": str(user.id),
                "role": "admin",
                "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
            },
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=token_with_forged_role
        )
        current_user = get_current_user(credentials, self.session)
        self.assertEqual(current_user.role, "citizen")
        self.assertIs(require_roles("citizen")(current_user), user)
        with self.assertRaises(HTTPException) as raised:
            require_roles("admin")(current_user)
        self.assertEqual(raised.exception.status_code, 403)

    def test_invalid_and_expired_tokens_are_rejected(self) -> None:
        invalid_credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials="not-a-jwt"
        )
        with self.assertRaises(HTTPException) as invalid:
            get_current_user(invalid_credentials, self.session)
        self.assertEqual(invalid.exception.status_code, 401)

        user = User(
            name="Test Citizen",
            email="citizen@example.test",
            password_hash=hash_password("Correct horse battery staple"),
        )
        self.session.add(user)
        self.session.commit()
        expired_token = jwt.encode(
            {
                "sub": str(user.id),
                "role": "citizen",
                "exp": datetime.now(timezone.utc) - timedelta(minutes=1),
            },
            settings.JWT_SECRET_KEY,
            algorithm=settings.JWT_ALGORITHM,
        )
        expired_credentials = HTTPAuthorizationCredentials(
            scheme="Bearer", credentials=expired_token
        )
        with self.assertRaises(HTTPException) as expired:
            get_current_user(expired_credentials, self.session)
        self.assertEqual(expired.exception.status_code, 401)

    def test_access_token_has_subject_role_and_expiration(self) -> None:
        token = create_access_token(12, "citizen")
        claims = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
        )
        self.assertEqual(claims["sub"], "12")
        self.assertEqual(claims["role"], "citizen")
        self.assertGreater(claims["exp"], datetime.now(timezone.utc).timestamp())


if __name__ == "__main__":
    unittest.main()
