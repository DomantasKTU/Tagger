import unittest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from saitynai.models.models import Base, Collection, Post, PostTags, Tag, User


class TagRelationshipTests(unittest.TestCase):
    def setUp(self):
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)

    def tearDown(self):
        Base.metadata.drop_all(self.engine)
        self.engine.dispose()

    def test_tag_can_be_associated_with_multiple_posts(self):
        with Session(self.engine) as db:
            user = User(username="test-user", password_hash="test-hash")
            collection = Collection(user=user, name="Photos")
            first_post = Post(
                collection=collection,
                image_path="/first.png",
            )
            second_post = Post(
                collection=collection,
                image_path="/second.png",
            )
            shared_tag = Tag(name="nature", posts=[first_post, second_post])
            db.add(shared_tag)
            db.commit()

            db.expire_all()
            stored_tag = db.scalar(select(Tag).where(Tag.name == "nature"))
            self.assertEqual({post.id for post in stored_tag.posts}, {first_post.id, second_post.id})
            associations = db.scalars(select(PostTags)).all()
            self.assertEqual(
                {(association.post_id, association.tag_id) for association in associations},
                {(first_post.id, stored_tag.id), (second_post.id, stored_tag.id)},
            )
            self.assertTrue(
                all(association.created_ad is not None for association in associations)
            )


if __name__ == "__main__":
    unittest.main()