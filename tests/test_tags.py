import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from saitynai.database import get_db
from saitynai.main import app
from saitynai.models.models import Base, Collection, Post, Tag, User
from saitynai.security import get_optional_authenticated_user, require_authenticated_user


class TagRoutesTests(unittest.TestCase):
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
        user = User(id=1, username="test-user", password_hash="test-hash", role="admin")
        collection = Collection(id=1, user=user, name="Photos")
        self.db.add_all(
            [
                user,
                collection,
                Post(id=1, user=user, collection=collection, image_path="/one.png"),
                Post(id=2, user=user, collection=collection, image_path="/two.png"),
            ]
        )
        self.db.commit()

        def override_get_db():
            yield self.db

        app.dependency_overrides[get_db] = override_get_db
        app.dependency_overrides[get_optional_authenticated_user] = lambda: user
        app.dependency_overrides[require_authenticated_user] = lambda: user
        self.client = TestClient(app)

    def tearDown(self):
        app.dependency_overrides.clear()
        self.db.close()
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def create_tag(self, name):
        return self.client.post("/api/tags", json={"name": name})

    def test_create_and_list_tags(self):
        created = self.create_tag("nature")
        self.create_tag("architecture")
        listed = self.client.get("/api/tags")

        self.assertEqual(created.status_code, 201)
        self.assertEqual(created.json()["name"], "nature")
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(
            [tag["name"] for tag in listed.json()],
            ["architecture", "nature"],
        )

    def test_tag_lists_use_default_and_explicit_pagination(self):
        tags = [Tag(name=f"tag-{index:03}") for index in range(51)]
        post = self.db.get(Post, 1)
        post.tags.extend(tags)
        self.db.commit()

        catalog_page = self.client.get("/api/tags")
        catalog_next_page = self.client.get(
            "/api/tags", params={"skip": 50, "limit": 10}
        )
        post_tags_page = self.client.get("/api/collections/1/posts/1/tags")
        post_tags_next_page = self.client.get(
            "/api/collections/1/posts/1/tags", params={"skip": 50, "limit": 10}
        )

        self.assertEqual(len(catalog_page.json()), 50)
        self.assertEqual([tag["name"] for tag in catalog_next_page.json()], ["tag-050"])
        self.assertEqual(len(post_tags_page.json()), 50)
        self.assertEqual([tag["name"] for tag in post_tags_next_page.json()], ["tag-050"])

    def test_create_tag_validates_name_and_rejects_duplicate(self):
        invalid = self.client.post("/api/tags", json={"name": ""})
        self.create_tag("nature")
        duplicate = self.create_tag("nature")

        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(duplicate.status_code, 409)

    def test_associate_tag_with_post_and_list_associations(self):
        tag = self.create_tag("nature").json()
        association = self.client.post(
            "/api/collections/1/posts/1/tags", json={"tag_id": tag["id"]}
        )
        listed = self.client.get("/api/collections/1/posts/1/tags")

        self.assertEqual(association.status_code, 201)
        self.assertEqual(
            association.json(), {"post_id": 1, "tag_id": tag["id"]}
        )
        self.assertEqual([item["id"] for item in listed.json()], [tag["id"]])

    def test_same_tag_can_be_associated_with_multiple_posts(self):
        tag = self.create_tag("nature").json()
        first = self.client.post(
            "/api/collections/1/posts/1/tags", json={"tag_id": tag["id"]}
        )
        second = self.client.post(
            "/api/collections/1/posts/2/tags", json={"tag_id": tag["id"]}
        )

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 201)

    def test_duplicate_association_returns_conflict(self):
        tag = self.create_tag("nature").json()
        url = "/api/collections/1/posts/1/tags"
        self.client.post(url, json={"tag_id": tag["id"]})

        duplicate = self.client.post(url, json={"tag_id": tag["id"]})

        self.assertEqual(duplicate.status_code, 409)

    def test_get_association_and_replacement(self):
        original_tag = self.create_tag("nature").json()
        replacement_tag = self.create_tag("outdoors").json()
        base_url = "/api/collections/1/posts/1/tags"
        self.client.post(base_url, json={"tag_id": original_tag["id"]})

        fetched = self.client.get(f"{base_url}/{original_tag['id']}")
        replaced = self.client.put(
            f"{base_url}/{original_tag['id']}",
            json={"post_id": 1, "tag_id": replacement_tag["id"]},
        )

        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.json()["id"], original_tag["id"])
        self.assertEqual(replaced.status_code, 200)
        self.assertEqual(
            replaced.json(), {"post_id": 1, "tag_id": replacement_tag["id"]}
        )
        associated = self.client.get(base_url).json()
        self.assertEqual([tag["id"] for tag in associated], [replacement_tag["id"]])

    def test_update_association_rejects_mismatched_post_id(self):
        tag = self.create_tag("nature").json()
        base_url = "/api/collections/1/posts/1/tags"
        self.client.post(base_url, json={"tag_id": tag["id"]})

        response = self.client.put(
            f"{base_url}/{tag['id']}",
            json={"post_id": 2, "tag_id": tag["id"]},
        )

        self.assertEqual(response.status_code, 400)

    def test_delete_association_keeps_tag_in_catalog(self):
        tag = self.create_tag("nature").json()
        base_url = "/api/collections/1/posts/1/tags"
        self.client.post(base_url, json={"tag_id": tag["id"]})

        deleted = self.client.delete(f"{base_url}/{tag['id']}")
        remaining_tags = self.client.get("/api/tags")
        post_tags = self.client.get(base_url)

        self.assertEqual(deleted.status_code, 204)
        self.assertEqual([item["id"] for item in remaining_tags.json()], [tag["id"]])
        self.assertEqual(post_tags.json(), [])

    def test_association_routes_return_not_found_for_missing_resources(self):
        missing_post = self.client.get("/api/collections/999/posts/1/tags")
        missing_tag = self.client.post(
            "/api/collections/1/posts/1/tags", json={"tag_id": 999}
        )
        missing_association = self.client.get(
            "/api/collections/1/posts/1/tags/999"
        )

        self.assertEqual(missing_post.status_code, 404)
        self.assertEqual(missing_tag.status_code, 404)
        self.assertEqual(missing_association.status_code, 404)

    def test_association_path_ids_must_be_positive(self):
        response = self.client.get("/api/collections/0/posts/1/tags")

        self.assertEqual(response.status_code, 422)

    def test_route_responses_are_declared_in_openapi(self):
        paths = self.client.get("/openapi.json").json()["paths"]
        collection_create = paths["/api/collections"]["post"]["responses"]
        post_create = paths["/api/collections/{col_id}/posts"]["post"]["responses"]
        tag_create = paths["/api/tags"]["post"]["responses"]
        association_update = paths[
            "/api/collections/{col_id}/posts/{post_id}/tags/{tag_id}"
        ]["put"]["responses"]

        self.assertTrue({"201", "404", "422", "500"}.issubset(collection_create))
        self.assertTrue(
            {"201", "404", "413", "415", "422", "500"}.issubset(post_create)
        )
        self.assertTrue({"201", "409", "422", "500"}.issubset(tag_create))
        self.assertTrue(
            {"200", "400", "404", "409", "422", "500"}.issubset(association_update)
        )


if __name__ == "__main__":
    unittest.main()