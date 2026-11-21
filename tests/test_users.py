import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from saitynai.config import settings
from saitynai.database import get_db
from saitynai.main import app
from saitynai.models.models import Base, User
from saitynai.services.auth import create_access_token


class UserRoutesTests(unittest.TestCase):
    def setUp(self):
        self.secret_patch = patch.object(
            settings, "JWT_SECRET_KEY", "user-routes-test-secret-with-32-bytes"
        )
        self.secret_patch.start()
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        with self.session_factory() as db:
            db.add_all(
                [
                    User(id=1, username="alice", password_hash="alice-secret-hash"),
                    User(id=2, username="bob", password_hash="bob-secret-hash"),
                    User(
                        id=3,
                        username="admin",
                        password_hash="admin-secret-hash",
                        role="admin",
                    ),
                ]
            )
            db.commit()

        def override_get_db():
            with self.session_factory() as db:
                yield db

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        self.user_headers = self._headers(1, "user")
        self.admin_headers = self._headers(3, "admin")

    def tearDown(self):
        app.dependency_overrides.clear()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()
        self.secret_patch.stop()

    @staticmethod
    def _headers(user_id, role):
        token, _ = create_access_token(user_id, role)
        return {"Authorization": f"Bearer {token}"}

    def test_user_list_is_admin_only_and_profiles_are_public(self):
        anonymous_list = self.client.get("/api/users")
        regular_list = self.client.get("/api/users", headers=self.user_headers)
        listed = self.client.get("/api/users", headers=self.admin_headers)
        fetched = self.client.get("/api/users/alice")

        self.assertEqual(anonymous_list.status_code, 401)
        self.assertEqual(regular_list.status_code, 403)
        self.assertEqual(listed.status_code, 200)
        self.assertEqual([user["username"] for user in listed.json()], ["admin", "alice", "bob"])
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["username"], "alice")
        self.assertNotIn("password_hash", fetched.json())

    def test_user_creation_is_public_and_duplicate_username_conflicts(self):
        created = self.client.post(
            "/api/users",
            json={"username": "carol", "password": "correct-horse-battery"},
        )
        duplicate = self.client.post(
            "/api/users",
            json={"username": "carol", "password": "correct-horse-battery"},
        )

        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["role"], "user")
        self.assertNotIn("password_hash", created.json())
        self.assertEqual(duplicate.status_code, 409)

    def test_only_admin_can_update_user_by_username(self):
        anonymous = self.client.patch("/api/users/alice", json={"role": "admin"})
        regular = self.client.patch(
            "/api/users/alice", json={"role": "admin"}, headers=self.user_headers
        )
        null_username = self.client.patch(
            "/api/users/alice",
            json={"username": None},
            headers=self.admin_headers,
        )
        updated = self.client.patch(
            "/api/users/alice",
            json={"username": "alice-renamed", "role": "admin"},
            headers=self.admin_headers,
        )

        self.assertEqual(anonymous.status_code, 401)
        self.assertEqual(regular.status_code, 403)
        self.assertEqual(null_username.status_code, 422)
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.json()["username"], "alice-renamed")
        self.assertEqual(updated.json()["role"], "admin")
        self.assertEqual(self.client.get("/api/users/alice").status_code, 404)

    def test_only_admin_can_delete_user_by_username(self):
        denied = self.client.delete("/api/users/bob", headers=self.user_headers)
        deleted = self.client.delete("/api/users/bob", headers=self.admin_headers)

        self.assertEqual(denied.status_code, 403)
        self.assertEqual(deleted.status_code, 204)
        self.assertEqual(self.client.get("/api/users/bob").status_code, 404)


if __name__ == "__main__":
    unittest.main()
