import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from saitynai.config import settings
from saitynai.database import get_db
from saitynai.main import app
from saitynai.models.models import Base
from saitynai.services.auth import decode_access_token


class AuthRoutesTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)

        def override_get_db():
            with self.session_factory() as db:
                yield db

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app, base_url="https://testserver")
        self.secret_patch = patch.object(
            settings, "JWT_SECRET_KEY", "test-secret-key-with-at-least-32-bytes"
        )
        self.secret_patch.start()

    def tearDown(self):
        self.secret_patch.stop()
        app.dependency_overrides.clear()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def register(self, **overrides):
        payload = {"username": "alice", "password": "correct-horse-battery"}
        payload.update(overrides)
        return self.client.post("/api/auth/register", json=payload)

    def test_register_creates_regular_user_without_exposing_password(self):
        response = self.register(role="admin")

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["username"], "alice")
        self.assertEqual(response.json()["role"], "user")
        self.assertNotIn("password", response.json())
        self.assertNotIn("password_hash", response.json())

    def test_register_rejects_duplicate_username(self):
        self.register()

        response = self.register()

        self.assertEqual(response.status_code, 409)

    def test_login_sets_access_cookie_without_returning_token_and_rejects_bad_password(self):
        self.register()

        response = self.client.post(
            "/api/auth/login",
            json={"username": "alice", "password": "correct-horse-battery"},
        )
        invalid = self.client.post(
            "/api/auth/login",
            json={"username": "alice", "password": "incorrect-password"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertGreater(response.json()["expires_in"], 0)
        self.assertNotIn("access_token", response.json())
        self.assertNotIn("refresh_token", response.json())
        refresh_cookie = response.headers["set-cookie"]
        access_token = response.cookies.get("access_token")
        self.assertIsNotNone(access_token)
        self.assertIn("HttpOnly", refresh_cookie)
        self.assertIn("refresh_token=", refresh_cookie)
        self.assertIn("Secure", refresh_cookie)
        self.assertIn("SameSite=lax", refresh_cookie)
        self.assertIn("Path=/api/auth", refresh_cookie)
        claims = decode_access_token(access_token)
        self.assertEqual(claims["role"], "user")
        self.assertEqual(invalid.status_code, 401)

    def test_logout_does_not_revoke_the_access_token(self):
        self.register()
        login = self.client.post(
            "/api/auth/login",
            json={"username": "alice", "password": "correct-horse-battery"},
        )
        token = login.cookies.get("access_token")

        logout = self.client.post(
            "/api/auth/logout", headers={"Authorization": f"Bearer {token}"}
        )
        second_logout = self.client.post(
            "/api/auth/logout", headers={"Authorization": f"Bearer {token}"}
        )

        self.assertEqual(logout.status_code, 204)
        self.assertEqual(second_logout.status_code, 204)

    def test_session_returns_remaining_access_token_lifetime(self):
        self.register()
        self.client.post(
            "/api/auth/login",
            json={"username": "alice", "password": "correct-horse-battery"},
        )

        response = self.client.get("/api/auth/session")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["username"], "alice")
        self.assertGreater(response.json()["expires_in"], 0)

    def test_logout_requires_a_bearer_token(self):
        response = self.client.post("/api/auth/logout")

        self.assertEqual(response.status_code, 401)

    def test_refresh_rotates_token_and_rejects_reuse(self):
        self.register()
        login = self.client.post(
            "/api/auth/login",
            json={"username": "alice", "password": "correct-horse-battery"},
        )
        original_refresh_token = login.cookies.get("refresh_token")
        self.assertIsNotNone(original_refresh_token)

        refreshed = self.client.post("/api/auth/refresh")
        rotated_refresh_token = refreshed.cookies.get("refresh_token")
        self.client.cookies.set(
            "refresh_token", original_refresh_token, path="/api/auth"
        )
        replay = self.client.post("/api/auth/refresh")

        self.assertEqual(refreshed.status_code, 200)
        self.assertGreater(refreshed.json()["expires_in"], 0)
        self.assertNotIn("access_token", refreshed.json())
        self.assertNotIn("refresh_token", refreshed.json())
        self.assertNotEqual(rotated_refresh_token, original_refresh_token)
        self.assertEqual(
            decode_access_token(refreshed.cookies.get("access_token"))["role"], "user"
        )
        self.assertEqual(replay.status_code, 401)

    def test_logout_invalidates_provided_refresh_token(self):
        self.register()
        login = self.client.post(
            "/api/auth/login",
            json={"username": "alice", "password": "correct-horse-battery"},
        )
        access_token = login.cookies.get("access_token")
        refresh_token = login.cookies.get("refresh_token")

        logout = self.client.post(
            "/api/auth/logout",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        self.client.cookies.set("refresh_token", refresh_token, path="/api/auth")
        refreshed = self.client.post("/api/auth/refresh")

        self.assertEqual(logout.status_code, 204)
        self.assertIn("refresh_token=", logout.headers["set-cookie"])
        self.assertEqual(refreshed.status_code, 401)


if __name__ == "__main__":
    unittest.main()