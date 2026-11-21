import unittest
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from saitynai.database import get_db
from saitynai.main import app
from saitynai.models.models import Base, Collection, User
from saitynai.security import get_optional_authenticated_user, require_authenticated_user
from saitynai.services.images import UPLOAD_DIR


class PostRoutesTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        testing_session = sessionmaker(
            bind=self.engine,
            autoflush=False,
            expire_on_commit=False,
        )
        Base.metadata.create_all(self.engine)
        self.db = testing_session()
        self.db.add_all(
            [
                User(id=1, username="test-user", password_hash="test-hash", role="admin"),
                User(id=2, username="other-user", password_hash="test-hash"),
                Collection(id=1, user_id=1, name="First"),
                Collection(id=2, user_id=2, name="Second"),
            ]
        )
        self.db.commit()
        self.uploaded_files: list[Path] = []

        def override_get_db():
            yield self.db

        app.dependency_overrides[get_db] = override_get_db
        admin = self.db.get(User, 1)
        app.dependency_overrides[get_optional_authenticated_user] = lambda: admin
        app.dependency_overrides[require_authenticated_user] = lambda: admin
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        for image_path in self.uploaded_files:
            image_path.unlink(missing_ok=True)
        self.db.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def upload_post(self, col_id=1, image=b"\x89PNG\r\n\x1a\ntest-image", **data):
        response = self.client.post(
            f"/api/collections/{col_id}/posts",
            data={"title": "Example", "description": "A post", **data},
            files={"image": ("image.png", image, "image/png")},
        )
        if response.status_code == 201:
            filename = Path(response.json()["image_path"]).name
            self.uploaded_files.append(UPLOAD_DIR / filename)
        return response

    def test_create_post_stores_and_serves_image(self):
        image = b"\x89PNG\r\n\x1a\nimage-content"

        response = self.upload_post(image=image)

        self.assertEqual(response.status_code, 201)
        post = response.json()
        self.assertEqual(post["user_id"], 1)
        self.assertEqual(post["collection_id"], 1)
        self.assertEqual(post["title"], "Example")
        self.assertTrue(post["image_path"].startswith("/uploads/"))
        self.assertEqual((UPLOAD_DIR / Path(post["image_path"]).name).read_bytes(), image)
        self.assertEqual(self.client.get(post["image_path"]).content, image)

    def test_create_post_requires_image(self):
        response = self.client.post(
            "/api/collections/1/posts",
            data={"title": "Example", "description": "A post"},
        )

        self.assertEqual(response.status_code, 422)

    def test_create_post_rejects_non_image_data(self):
        response = self.upload_post(image=b"not-an-image")

        self.assertEqual(response.status_code, 415)

    def test_create_post_rejects_missing_collection(self):
        response = self.upload_post(col_id=999)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Collection not found")

    def test_list_posts_is_scoped_and_paginated(self):
        first = self.upload_post(title="First post")
        second = self.upload_post(title="Second post")
        self.upload_post(col_id=2, title="Other collection post")

        response = self.client.get("/api/collections/1/posts")
        page = self.client.get(
            "/api/collections/1/posts", params={"skip": 1, "limit": 1}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([post["id"] for post in response.json()], [second.json()["id"], first.json()["id"]])
        self.assertEqual([post["title"] for post in page.json()], ["First post"])

    def test_list_posts_rejects_missing_collection_and_invalid_limit(self):
        missing = self.client.get("/api/collections/999/posts")
        invalid_limit = self.client.get(
            "/api/collections/1/posts", params={"limit": 0}
        )

        self.assertEqual(missing.status_code, 404)
        self.assertEqual(invalid_limit.status_code, 422)

    def test_post_path_ids_must_be_positive(self):
        response = self.client.get("/api/collections/0/posts/1")

        self.assertEqual(response.status_code, 422)

    def test_get_post_is_scoped_to_collection(self):
        created = self.upload_post()
        post_id = created.json()["id"]

        response = self.client.get(f"/api/collections/1/posts/{post_id}")
        wrong_collection = self.client.get(f"/api/collections/2/posts/{post_id}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], post_id)
        self.assertEqual(wrong_collection.status_code, 404)

    def test_get_missing_post_returns_404(self):
        response = self.client.get("/api/collections/1/posts/999")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Post not found")

    def test_update_post_without_image(self):
        created = self.upload_post()
        original_image_path = created.json()["image_path"]

        response = self.client.put(
            f"/api/collections/1/posts/{created.json()['id']}",
            data={"title": "Updated", "description": "Updated description"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["title"], "Updated")
        self.assertEqual(response.json()["description"], "Updated description")
        self.assertEqual(response.json()["image_path"], original_image_path)
        self.assertEqual(self.client.get(original_image_path).status_code, 200)

    def test_update_post_replaces_image_and_removes_old_file(self):
        created = self.upload_post()
        old_image_path = created.json()["image_path"]
        new_image = b"\xff\xd8\xffreplacement"

        response = self.client.put(
            f"/api/collections/1/posts/{created.json()['id']}",
            data={"title": "Updated", "description": "Updated description"},
            files={"image": ("replacement.jpg", new_image, "image/jpeg")},
        )
        if response.status_code == 200:
            new_filename = Path(response.json()["image_path"]).name
            self.uploaded_files.append(UPLOAD_DIR / new_filename)

        self.assertEqual(response.status_code, 200)
        self.assertNotEqual(response.json()["image_path"], old_image_path)
        self.assertEqual(self.client.get(old_image_path).status_code, 404)
        self.assertEqual(self.client.get(response.json()["image_path"]).content, new_image)

    def test_update_missing_post_returns_404(self):
        response = self.client.put(
            "/api/collections/1/posts/999",
            data={"title": "Updated", "description": "Updated description"},
        )

        self.assertEqual(response.status_code, 404)

    def test_delete_post_removes_image(self):
        created = self.upload_post()
        image_path = created.json()["image_path"]

        response = self.client.delete(f"/api/collections/1/posts/{created.json()['id']}")

        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get(image_path).status_code, 404)
        self.assertEqual(
            self.client.get(f"/api/collections/1/posts/{created.json()['id']}").status_code,
            404,
        )

    def test_delete_missing_post_returns_404(self):
        response = self.client.delete("/api/collections/1/posts/999")

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()