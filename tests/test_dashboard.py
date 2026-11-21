import unittest
from datetime import datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from saitynai.database import get_db
from saitynai.main import app
from saitynai.models.models import Base, Collection, Post, Tag, User
from saitynai.security import get_optional_authenticated_user, require_authenticated_user


class DashboardRouteTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.db = Session(self.engine)

        def override_get_db():
            yield self.db

        app.dependency_overrides[get_db] = override_get_db
        self.admin = User(id=1, username="test-admin", password_hash="test-hash", role="admin")
        app.dependency_overrides[get_optional_authenticated_user] = lambda: self.admin
        app.dependency_overrides[require_authenticated_user] = lambda: self.admin
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def test_dashboard_counts_and_limits_ranked_resources(self):
        user = self.admin
        collections = [
            Collection(id=index, user=user, name=f"Collection {index}")
            for index in range(1, 37)
        ]
        self.db.add_all(collections)
        self.db.add_all(
            [
                Tag(name=f"tag-{index}")
                for index in range(1, 4)
            ]
        )
        posts = []
        created_at = datetime(2026, 1, 1)
        for collection in collections:
            for post_index in range(collection.id - 1):
                posts.append(
                    Post(
                        user=user,
                        collection_id=collection.id,
                        title=f"Post {collection.id}-{post_index}",
                        image_path="/sample.png",
                        created_at=created_at,
                    )
                )
                created_at += timedelta(seconds=1)
        self.db.add_all(posts)
        self.db.commit()

        response = self.client.get("/api/dashboard")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(
            payload["counts"],
            {"collections": 36, "posts": len(posts), "tags": 3},
        )
        self.assertEqual(len(payload["top_collections"]), 35)
        self.assertEqual(payload["top_collections"][0]["id"], 36)
        self.assertEqual(payload["top_collections"][0]["post_count"], 35)
        self.assertNotIn(
            1,
            [collection["id"] for collection in payload["top_collections"]],
        )
        self.assertEqual(len(payload["newest_posts"]), 5)
        self.assertEqual(
            [post["created_at"] for post in payload["newest_posts"]],
            sorted(
                [post["created_at"] for post in payload["newest_posts"]],
                reverse=True,
            ),
        )

    def test_dashboard_handles_empty_database(self):
        response = self.client.get("/api/dashboard")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "counts": {"collections": 0, "posts": 0, "tags": 0},
                "top_collections": [],
                "newest_posts": [],
            },
        )


if __name__ == "__main__":
    unittest.main()