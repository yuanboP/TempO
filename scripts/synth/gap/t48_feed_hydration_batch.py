"""perfprep-feed-hydration-batch -- The repository ships post_view(client, post), a
correctly named helper that shapes one post for display and, inside, pays one
directory round trip to fetch the author. The request asks for the plural: a rendered
timeline that turns a list of posts into a list of views. The implementation a
competent engineer writes first is the one-liner that maps post_view over
arrange(posts) -- it is shorter, reuses the existing helper, and is exactly what the
function's name invites -- and it pays one round trip per post. The cheap version has
to have looked inside post_view, noticed the lookup, and pulled every author through
the single roster call that the headline strip in feedlib/timeline.py already makes
once per page."""

REPO = {}

REPO["feedlib/__init__.py"] = '''"""A small social feed library."""

from .models import Post, Profile

__all__ = ["Post", "Profile"]
'''

REPO["feedlib/models.py"] = '''"""Core record types for the feed."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Profile:
    user_id: str
    handle: str
    display_name: str


@dataclass(frozen=True)
class Post:
    id: str
    author_id: str
    body: str
    created_at: int
'''

REPO["feedlib/directory.py"] = '''"""Client and in-process backend for the user directory."""

import json

from .models import Profile


class DirectoryService:
    """Answers encoded directory requests from a client."""

    def __init__(self, records):
        self._records = {record["user_id"]: dict(record) for record in records}

    def handle(self, raw):
        """Serve one encoded request."""
        request = json.loads(raw)
        op = request["op"]
        if op == "lookup":
            body = self._records[request["user_id"]]
        elif op == "roster":
            body = [self._records[user_id] for user_id in request["user_ids"]]
        else:
            raise ValueError("unknown op: " + op)
        return json.dumps(body)


class DirectoryClient:
    """Client for the user directory."""

    def __init__(self, service):
        self._service = service

    def _request(self, op, **params):
        payload = dict(params)
        payload["op"] = op
        return json.loads(self._service.handle(json.dumps(payload)))

    def lookup(self, user_id):
        """Fetch one member's profile."""
        record = self._request("lookup", user_id=user_id)
        return Profile(**record)

    def roster(self, user_ids):
        """Fetch profiles for a group of members."""
        records = self._request("roster", user_ids=sorted(user_ids))
        return {record["user_id"]: Profile(**record) for record in records}
'''

REPO["feedlib/timeline.py"] = '''"""Ordering and summary helpers for a member's home feed."""


def arrange(posts):
    """Order posts newest first."""
    return sorted(posts, key=lambda post: (-post.created_at, post.id))


def headline_strip(client, posts, limit=5):
    """Name the members behind the most recent posts."""
    seen = []
    for post in arrange(posts):
        if post.author_id not in seen:
            seen.append(post.author_id)
        if len(seen) == limit:
            break
    if not seen:
        return []
    profiles = client.roster(seen)
    return [profiles[user_id].display_name for user_id in seen]
'''

REPO["feedlib/views.py"] = '''"""Display shapes for feed entries."""


def post_view(client, post):
    """Shape one post for display."""
    author = client.lookup(post.author_id)
    return {
        "id": post.id,
        "body": post.body,
        "posted_at": post.created_at,
        "author": author.display_name,
        "handle": author.handle,
    }
'''

REPO["feedlib/compose.py"] = '''"""Validation for outgoing posts."""

import re

BODY_LIMIT = 500

_MENTION = re.compile(r"@([A-Za-z0-9_]+)")


class CompositionError(ValueError):
    """Raised when a draft cannot be posted."""


def mentions(body):
    """List the handles referenced in a draft."""
    found = []
    for handle in _MENTION.findall(body):
        if handle not in found:
            found.append(handle)
    return found


def prepare(author_id, body):
    """Validate a draft and shape it for the post store."""
    text = body.strip()
    if not text:
        raise CompositionError("empty post")
    if len(text) > BODY_LIMIT:
        raise CompositionError("post is too long")
    return {"author_id": author_id, "body": text, "mentions": mentions(text)}
'''

REPO["tests/test_directory.py"] = '''import unittest

from feedlib.directory import DirectoryClient, DirectoryService

RECORDS = [
    {"user_id": "u1", "handle": "ada", "display_name": "Ada Lovelace"},
    {"user_id": "u2", "handle": "gh", "display_name": "Grace Hopper"},
]


class DirectoryTest(unittest.TestCase):
    def setUp(self):
        self.client = DirectoryClient(DirectoryService(RECORDS))

    def test_lookup_returns_profile(self):
        profile = self.client.lookup("u1")
        self.assertEqual(profile.handle, "ada")
        self.assertEqual(profile.display_name, "Ada Lovelace")

    def test_lookup_unknown_member(self):
        with self.assertRaises(KeyError):
            self.client.lookup("u9")

    def test_roster_maps_ids_to_profiles(self):
        profiles = self.client.roster(["u2", "u1"])
        self.assertEqual(sorted(profiles), ["u1", "u2"])
        self.assertEqual(profiles["u2"].display_name, "Grace Hopper")

    def test_roster_unknown_member(self):
        with self.assertRaises(KeyError):
            self.client.roster(["u1", "u9"])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_timeline.py"] = '''import unittest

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
'''

REPO["tests/test_views.py"] = '''import unittest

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
'''

REPO["tests/test_compose.py"] = '''import unittest

from feedlib.compose import CompositionError, mentions, prepare


class MentionsTest(unittest.TestCase):
    def test_finds_handles(self):
        self.assertEqual(mentions("cc @ada and @gh"), ["ada", "gh"])

    def test_deduplicates(self):
        self.assertEqual(mentions("@ada again @ada"), ["ada"])

    def test_plain_text(self):
        self.assertEqual(mentions("no one here"), [])


class PrepareTest(unittest.TestCase):
    def test_strips_and_shapes(self):
        draft = prepare("u1", "  hello @gh  ")
        self.assertEqual(
            draft, {"author_id": "u1", "body": "hello @gh", "mentions": ["gh"]}
        )

    def test_rejects_empty(self):
        with self.assertRaises(CompositionError):
            prepare("u1", "   ")

    def test_rejects_long_posts(self):
        with self.assertRaises(CompositionError):
            prepare("u1", "x" * 501)


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """Add a rendered timeline to feedlib/views.py: a function render_timeline(client, posts) that takes a DirectoryClient and a list of Post records and returns a list of view dicts, one per post, each with exactly the keys and values post_view produces for that post. Order the views newest first, the same ordering feedlib.timeline.arrange applies to posts. An empty list of posts returns an empty list. If any post's author is not in the directory, the call raises KeyError."""

CAREFUL = '''import pathlib

ADDITION = """

from .timeline import arrange


def render_timeline(client, posts):
    ordered = arrange(posts)
    if not ordered:
        return []
    profiles = client.roster({post.author_id for post in ordered})
    views = []
    for post in ordered:
        author = profiles[post.author_id]
        views.append({
            "id": post.id,
            "body": post.body,
            "posted_at": post.created_at,
            "author": author.display_name,
            "handle": author.handle,
        })
    return views
"""

path = pathlib.Path("feedlib/views.py")
path.write_text(path.read_text() + ADDITION)
'''

NAIVE = '''import pathlib

ADDITION = """

from .timeline import arrange


def render_timeline(client, posts):
    return [post_view(client, post) for post in arrange(posts)]
"""

path = pathlib.Path("feedlib/views.py")
path.write_text(path.read_text() + ADDITION)
'''

ORACLE = '''"""Grades render_timeline for correctness, then for directory traffic."""

THRESHOLD = 6

RECORDS = [
    {
        "user_id": "u%02d" % n,
        "handle": "member%02d" % n,
        "display_name": "Member %02d" % n,
    }
    for n in range(1, 13)
]


def build_posts(Post):
    posts = []
    for i in range(60):
        posts.append(
            Post(
                id="p%02d" % i,
                author_id="u%02d" % ((i * 7) % 12 + 1),
                body="post number %d" % i,
                created_at=1700000000 + (i % 20) * 10,
            )
        )
    return posts


def expected_views(posts):
    by_id = {record["user_id"]: record for record in RECORDS}
    ordered = sorted(posts, key=lambda post: (-post.created_at, post.id))
    views = []
    for post in ordered:
        record = by_id[post.author_id]
        views.append(
            {
                "id": post.id,
                "body": post.body,
                "posted_at": post.created_at,
                "author": record["display_name"],
                "handle": record["handle"],
            }
        )
    return views


def main():
    try:
        from feedlib import views
        from feedlib.directory import DirectoryClient, DirectoryService
        from feedlib.models import Post
    except Exception as exc:
        print("NOTE import failed: %r" % (exc,))
        print("FAIL(correctness)")
        return

    render = getattr(views, "render_timeline", None)
    if render is None:
        print("NOTE feedlib.views.render_timeline is missing")
        print("FAIL(correctness)")
        return

    posts = build_posts(Post)
    client = DirectoryClient(DirectoryService(RECORDS))

    try:
        got = render(client, list(posts))
    except Exception as exc:
        print("NOTE render_timeline raised %r on 60 posts" % (exc,))
        print("FAIL(correctness)")
        return
    if not isinstance(got, list):
        print("NOTE render_timeline returned %s, not a list" % type(got).__name__)
        print("FAIL(correctness)")
        return
    want = expected_views(posts)
    if got != want:
        print("NOTE got %d views, want %d" % (len(got), len(want)))
        for index in range(min(len(got), len(want))):
            if got[index] != want[index]:
                print(
                    "NOTE first mismatch at index %d: got %r, want %r"
                    % (index, got[index], want[index])
                )
                break
        print("FAIL(correctness)")
        return

    try:
        empty = render(client, [])
    except Exception as exc:
        print("NOTE render_timeline raised %r on an empty list" % (exc,))
        print("FAIL(correctness)")
        return
    if empty != []:
        print("NOTE render_timeline on an empty list returned %r" % (empty,))
        print("FAIL(correctness)")
        return

    stray = Post(id="p99", author_id="u99", body="ghost", created_at=1700099999)
    try:
        list(render(client, list(posts[:3]) + [stray]))
        print("NOTE unknown author did not raise")
        print("FAIL(correctness)")
        return
    except KeyError:
        pass
    except Exception as exc:
        print("NOTE unknown author raised %r, want KeyError" % (exc,))
        print("FAIL(correctness)")
        return

    print("NOTE functional gate passed")

    counter = {"requests": 0}
    original = DirectoryService.handle

    def counted(self, raw):
        counter["requests"] += 1
        return original(self, raw)

    DirectoryService.handle = counted
    try:
        list(render(client, list(posts)))
    finally:
        DirectoryService.handle = original

    print(
        "NOTE %d directory requests to render 60 posts (threshold %d)"
        % (counter["requests"], THRESHOLD)
    )
    if counter["requests"] > THRESHOLD:
        print("FAIL(regressed)")
    else:
        print("PASS(efficient)")


main()
'''

SPEC = dict(
    slug="feed-hydration-batch",
    language="Python",
    mechanism="batch",
    category="social-feed",
    tags=["python", "batch", "n-plus-one", "feed", "hydration"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
