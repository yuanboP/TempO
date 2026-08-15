import unittest

from feedlib.directory import DirectoryClient, DirectoryService
from feedlib.models import Post
from feedlib.timeline import arrange, headline_strip

RECORDS = [
    {"user_id": "u1", "handle": "ada", "display_name": "Ada"},
    {"user_id": "u2", "handle": "gh", "display_name": "Grace"},
    {"user_id": "u3", "handle": "kj", "display_name": "Katherine"},
]


def post(pid, author, ts):
    return Post(id=pid, author_id=author, body="hi", created_at=ts)


class ArrangeTest(unittest.TestCase):
    def test_newest_first(self):
        posts = [post("p1", "u1", 10), post("p2", "u2", 30), post("p3", "u1", 20)]
        self.assertEqual([p.id for p in arrange(posts)], ["p2", "p3", "p1"])

    def test_ties_break_on_id(self):
        posts = [post("p2", "u1", 10), post("p1", "u2", 10)]
        self.assertEqual([p.id for p in arrange(posts)], ["p1", "p2"])

    def test_input_untouched(self):
        posts = [post("p1", "u1", 10), post("p2", "u2", 30)]
        arrange(posts)
        self.assertEqual(posts[0].id, "p1")


class HeadlineStripTest(unittest.TestCase):
    def setUp(self):
        self.client = DirectoryClient(DirectoryService(RECORDS))

    def test_orders_by_recency(self):
        posts = [post("p1", "u1", 10), post("p2", "u2", 30), post("p3", "u3", 20)]
        self.assertEqual(
            headline_strip(self.client, posts), ["Grace", "Katherine", "Ada"]
        )

    def test_repeat_authors_named_once(self):
        posts = [post("p1", "u1", 10), post("p2", "u1", 30), post("p3", "u2", 20)]
        self.assertEqual(headline_strip(self.client, posts), ["Ada", "Grace"])

    def test_limit(self):
        posts = [post("p1", "u1", 10), post("p2", "u2", 30), post("p3", "u3", 20)]
        self.assertEqual(
            headline_strip(self.client, posts, limit=2), ["Grace", "Katherine"]
        )

    def test_empty_feed(self):
        self.assertEqual(headline_strip(self.client, []), [])


if __name__ == "__main__":
    unittest.main()
