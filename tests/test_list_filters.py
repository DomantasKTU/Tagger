import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from saitynai.database import get_db
from saitynai.main import app
from saitynai.models.models import Base, Collection, Post, Tag, User
from saitynai.security import get_optional_authenticated_user, require_authenticated_user


class ListFilterTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)

        self.user = User(username="test-user", password_hash="test-hash", role="admin")
        self.public_collection = Collection(
            user=self.user, name="Public Photos", is_public=True
        )
        self.private_collection = Collection(
            user=self.user, name="Private Notes", is_public=False
        )
        self.forest_post = Post(
            user=self.user,
            collection=self.public_collection,
            title="Forest trail",
            description="Green woods",
            image_path="/forest.png",
        )
        self.city_post = Post(
            user=self.user,
            collection=self.public_collection,
            title="City street",
            description="Night lights",
            image_path="/city.png",
        )
        self.nature_tag = Tag(name="nature walk")
        self.urban_tag = Tag(name="urban")
        self.forest_post.tags.append(self.nature_tag)
        self.city_post.tags.append(self.urban_tag)
        self.db.add_all(
            [
                self.public_collection,
                self.private_collection,
                self.forest_post,
                self.city_post,
            ]
        )
        self.db.commit()

        def override_get_db():
            yield self.db

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_optional_authenticated_user] = lambda: self.user
        app.dependency_overrides[require_authenticated_user] = lambda: self.user
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def test_collection_filters(self):
        response = self.client.get(
            "/api/collections",
            params={"name": "photo", "is_public": "true"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [collection["id"] for collection in response.json()],
            [self.public_collection.id],
        )

    def test_post_filters_combine_with_pagination(self):
        response = self.client.get(
            f"/api/collections/{self.public_collection.id}/posts",
            params={"title": "FOREST", "tag_id": self.nature_tag.id, "limit": 1},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([post["id"] for post in response.json()], [self.forest_post.id])

    def test_tag_catalog_name_filter_is_case_insensitive(self):
        response = self.client.get("/api/tags", params={"name": "NATURE"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual([tag["id"] for tag in response.json()], [self.nature_tag.id])

    def test_post_tag_name_filter_is_case_insensitive(self):
        response = self.client.get(
            f"/api/collections/{self.public_collection.id}/posts/{self.forest_post.id}/tags",
            params={"name": "WALK"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([tag["id"] for tag in response.json()], [self.nature_tag.id])


if __name__ == "__main__":
    unittest.main()