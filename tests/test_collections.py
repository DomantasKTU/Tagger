import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from saitynai.database import get_db
from saitynai.main import app
from saitynai.models.models import Base, Collection, Post, PostTags, Tag, User
from saitynai.security import get_optional_authenticated_user, require_authenticated_user


class CollectionRoutesTests(unittest.TestCase):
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
                Collection(id=1, user_id=1, name="First", is_public=0),
                Collection(id=2, user_id=2, name="Second", is_public=1),
            ]
        )
        self.db.commit()

        def override_get_db():
            yield self.db

        app.dependency_overrides[get_db] = override_get_db
        admin = self.db.get(User, 1)
        app.dependency_overrides[get_optional_authenticated_user] = lambda: admin
        app.dependency_overrides[require_authenticated_user] = lambda: admin
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def test_create_collection(self):
        response = self.client.post(
            "/api/collections",
            json={"name": "New collection", "description": "A description", "is_public": True},
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["name"], "New collection")
        self.assertEqual(response.json()["description"], "A description")
        self.assertTrue(response.json()["is_public"])
        self.assertEqual(response.json()["user_id"], 1)

    def test_create_collection_validates_name(self):
        response = self.client.post("/api/collections", json={"name": ""})

        self.assertEqual(response.status_code, 422)

    def test_list_collections_supports_filter_and_pagination(self):
        response = self.client.get("/api/collections", params={"user_id": 2})

        self.assertEqual(response.status_code, 200)
        self.assertEqual([item["name"] for item in response.json()], ["Second"])

        paginated = self.client.get(
            "/api/collections", params={"skip": 1, "limit": 1}
        )
        self.assertEqual(paginated.status_code, 200)
        self.assertEqual([item["name"] for item in paginated.json()], ["First"])

    def test_list_collections_validates_query_parameters(self):
        response = self.client.get("/api/collections", params={"limit": 0})

        self.assertEqual(response.status_code, 422)

    def test_get_collection(self):
        response = self.client.get("/api/collections/1")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["id"], 1)
        self.assertEqual(response.json()["name"], "First")

    def test_get_collection_tags_returns_only_assigned_tags(self):
        nature = Tag(id=1, name="nature")
        programming = Tag(id=2, name="programming")
        self.db.add_all([nature, programming])
        self.db.add_all(
            [
                Post(
                    id=1,
                    user_id=1,
                    collection_id=1,
                    image_path="/uploads/first.png",
                ),
                Post(
                    id=2,
                    user_id=2,
                    collection_id=2,
                    image_path="/uploads/second.png",
                ),
            ]
        )
        self.db.flush()
        self.db.add_all(
            [PostTags(post_id=1, tag_id=1), PostTags(post_id=2, tag_id=2)]
        )
        self.db.commit()

        response = self.client.get("/api/collections/1/tags")

        self.assertEqual(response.status_code, 200)
        self.assertEqual([tag["name"] for tag in response.json()], ["nature"])

    def test_get_missing_collection_returns_404(self):
        response = self.client.get("/api/collections/999")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Collection not found")

    def test_collection_id_must_be_positive(self):
        response = self.client.get("/api/collections/0")

        self.assertEqual(response.status_code, 422)

    def test_update_collection(self):
        response = self.client.patch(
            "/api/collections/1",
            json={"name": "Renamed", "description": "Updated", "is_public": True},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["name"], "Renamed")
        self.assertEqual(response.json()["description"], "Updated")
        self.assertTrue(response.json()["is_public"])

    def test_update_collection_can_change_only_provided_fields(self):
        response = self.client.patch(
            "/api/collections/1", json={"name": "Renamed"}
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["name"], "Renamed")
        self.assertIsNone(response.json()["description"])
        self.assertFalse(response.json()["is_public"])

    def test_update_collection_rejects_null_name(self):
        response = self.client.patch(
            "/api/collections/1",
            json={"name": None, "description": None, "is_public": False},
        )

        self.assertEqual(response.status_code, 422)

    def test_update_missing_collection_returns_404(self):
        response = self.client.patch(
            "/api/collections/999",
            json={"name": "Renamed", "description": None, "is_public": False},
        )

        self.assertEqual(response.status_code, 404)

    def test_delete_collection(self):
        response = self.client.delete("/api/collections/1")

        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get("/api/collections/1").status_code, 404)

    def test_delete_missing_collection_returns_404(self):
        response = self.client.delete("/api/collections/999")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["detail"], "Collection not found")


if __name__ == "__main__":
    unittest.main()
