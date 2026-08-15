import unittest

from feedlib.directory import DirectoryClient, DirectoryService
from feedlib.models import Post
from feedlib.views import post_view


class PostViewTest(unittest.TestCase):
    def setUp(self):
        records = [{"user_id": "u1", "handle": "ada", "display_name": "Ada Lovelace"}]
        self.client = DirectoryClient(DirectoryService(records))

    def test_shapes_a_post(self):
        post = Post(id="p1", author_id="u1", body="hello", created_at=1700000000)
        self.assertEqual(
            post_view(self.client, post),
            {
                "id": "p1",
                "body": "hello",
                "posted_at": 1700000000,
                "author": "Ada Lovelace",
                "handle": "ada",
            },
        )

    def test_unknown_author(self):
        post = Post(id="p1", author_id="u9", body="hello", created_at=1700000000)
        with self.assertRaises(KeyError):
            post_view(self.client, post)


if __name__ == "__main__":
    unittest.main()
