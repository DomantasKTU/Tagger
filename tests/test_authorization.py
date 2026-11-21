import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from saitynai.config import settings
from saitynai.database import get_db
from saitynai.main import app
from saitynai.models.models import Base, Collection, Post, PostTags, Tag, User
from saitynai.services.auth import create_access_token
from saitynai.services.images import UPLOAD_DIR


class AuthorizationTests(unittest.TestCase):
    def setUp(self):
        self.secret_patch = patch.object(
            settings, "JWT_SECRET_KEY", "authorization-test-key-with-32-bytes"
        )
        self.secret_patch.start()
        self.image_files = [
            UPLOAD_DIR / "authorization-public.png",
            UPLOAD_DIR / "authorization-private.png",
            UPLOAD_DIR / "fixture-test.webp",
        ]
        for image_file in self.image_files:
            if image_file.name == "fixture-test.webp":
                fixture_path = Path(__file__).resolve().parents[1] / "data" / "test-images" / "1.webp"
                image_file.write_bytes(fixture_path.read_bytes())
            else:
                image_file.write_bytes(b"\x89PNG\r\nauthorization-test")
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        with self.session_factory() as db:
            self.owner = User(id=1, username="owner", password_hash="unused")
            self.other = User(id=2, username="other", password_hash="unused")
            self.admin = User(
                id=3, username="admin", password_hash="unused", role="admin"
            )
            db.add_all([self.owner, self.other, self.admin])
            db.add_all(
                [
                    Collection(id=1, user=self.owner, name="Public", is_public=1),
                    Collection(id=2, user=self.owner, name="Private", is_public=0),
                    Collection(id=3, user=self.other, name="Other public", is_public=1),
                ]
            )
            db.add_all(
                [
                    Post(
                        id=1,
                        user=self.owner,
                        collection_id=1,
                        image_path="/uploads/authorization-public.png",
                    ),
                    Post(
                        id=2,
                        user=self.owner,
                        collection_id=2,
                        image_path="/uploads/authorization-private.png",
                    ),
                    Post(
                        id=3,
                        user=self.owner,
                        collection_id=1,
                        image_path="/uploads/fixture-test.webp",
                    ),
                ]
            )
            db.add(Tag(id=1, name="existing"))
            db.add(PostTags(post_id=1, tag_id=1))
            db.commit()

        def override_get_db():
            with self.session_factory() as db:
                yield db

        app.dependency_overrides[get_db] = override_get_db
        self.client = TestClient(app)
        self.owner_headers = self._headers(1)
        self.other_headers = self._headers(2)
        self.admin_headers = self._headers(3)

    def tearDown(self):
        app.dependency_overrides.clear()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()
        for image_file in self.image_files:
            image_file.unlink(missing_ok=True)
        self.secret_patch.stop()

    @staticmethod
    def _headers(user_id):
        token, _ = create_access_token(user_id, "user")
        return {"Authorization": f"Bearer {token}"}

    def test_collection_list_only_includes_public_or_owned_private(self):
        anonymous = self.client.get("/api/collections")
        owner = self.client.get("/api/collections", headers=self.owner_headers)
        other = self.client.get("/api/collections", headers=self.other_headers)
        admin = self.client.get("/api/collections", headers=self.admin_headers)

        self.assertEqual([item["id"] for item in anonymous.json()], [3, 1])
        self.assertEqual([item["id"] for item in owner.json()], [3, 2, 1])
        self.assertEqual([item["id"] for item in other.json()], [3, 1])
        self.assertEqual([item["id"] for item in admin.json()], [3, 2, 1])

    def test_private_collection_requires_owner_or_admin(self):
        self.assertEqual(self.client.get("/api/collections/2").status_code, 401)
        self.assertEqual(
            self.client.get("/api/collections/2", headers=self.other_headers).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/collections/2", headers=self.owner_headers).status_code,
            200,
        )
        self.assertEqual(
            self.client.get("/api/collections/2", headers=self.admin_headers).status_code,
            200,
        )

    def test_collection_creation_uses_authenticated_owner(self):
        response = self.client.post(
            "/api/collections",
            json={"user_id": 2, "name": "Owned by caller", "is_public": True},
            headers=self.owner_headers,
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["user_id"], 1)

    def test_public_resource_reads_are_anonymous_but_writes_need_owner(self):
        self.assertEqual(self.client.get("/api/collections/1").status_code, 200)
        self.assertEqual(
            self.client.get("/api/collections/1/posts").status_code, 200
        )
        self.assertEqual(
            self.client.get("/api/collections/1/posts/1/tags").status_code, 200
        )
        denied = self.client.put(
            "/api/collections/1",
            json={"name": "Changed", "description": None, "is_public": True},
            headers=self.other_headers,
        )
        allowed = self.client.put(
            "/api/collections/1",
            json={"name": "Changed", "description": None, "is_public": True},
            headers=self.owner_headers,
        )

        self.assertEqual(denied.status_code, 403)
        self.assertEqual(allowed.status_code, 200)

    def test_posts_and_post_tags_require_owner_or_admin_for_mutation(self):
        denied = self.client.post(
            "/api/collections/1/posts/1/tags",
            json={"tag_id": 1},
            headers=self.other_headers,
        )
        allowed = self.client.post(
            "/api/collections/1/posts/1/tags",
            json={"tag_id": 1},
            headers=self.owner_headers,
        )
        private_read = self.client.get("/api/collections/2/posts/2")
        other_private_read = self.client.get(
            "/api/collections/2/posts/2", headers=self.other_headers
        )

        self.assertEqual(denied.status_code, 403)
        self.assertEqual(allowed.status_code, 409)
        self.assertEqual(private_read.status_code, 401)
        self.assertEqual(other_private_read.status_code, 403)

        private_denied = self.client.post(
            "/api/collections/2/posts/2/tags",
            json={"tag_id": 1},
            headers=self.other_headers,
        )
        private_allowed = self.client.post(
            "/api/collections/2/posts/2/tags",
            json={"tag_id": 1},
            headers=self.owner_headers,
        )
        self.assertEqual(private_denied.status_code, 403)
        self.assertEqual(private_allowed.status_code, 201)

    def test_private_post_images_cannot_be_read_through_upload_url(self):
        public_image = self.client.get("/uploads/authorization-public.png")
        private_anonymous = self.client.get("/uploads/authorization-private.png")
        private_other = self.client.get(
            "/uploads/authorization-private.png", headers=self.other_headers
        )
        private_owner = self.client.get(
            "/uploads/authorization-private.png", headers=self.owner_headers
        )

        self.assertEqual(public_image.status_code, 200)
        self.assertEqual(private_anonymous.status_code, 401)
        self.assertEqual(private_other.status_code, 403)
        self.assertEqual(private_owner.status_code, 200)

    def test_image_url_serves_file_from_configured_storage(self):
        response = self.client.get("/uploads/fixture-test.webp")
        fixture_path = Path(__file__).resolve().parents[1] / "data" / "test-images" / "1.webp"

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, fixture_path.read_bytes())

    def test_summary_and_tag_creation_are_admin_only(self):
        self.assertEqual(self.client.get("/api/summary").status_code, 401)
        self.assertEqual(
            self.client.get("/api/summary", headers=self.owner_headers).status_code,
            403,
        )
        self.assertEqual(
            self.client.get("/api/summary", headers=self.admin_headers).status_code,
            200,
        )
        self.assertEqual(
            self.client.post("/api/tags", json={"name": "blocked"}).status_code,
            401,
        )
        self.assertEqual(
            self.client.post(
                "/api/tags",
                json={"name": "blocked"},
                headers=self.owner_headers,
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                "/api/tags",
                json={"name": "allowed"},
                headers=self.admin_headers,
            ).status_code,
            201,
        )


if __name__ == "__main__":
    unittest.main()