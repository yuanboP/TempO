"""Grades render_timeline for correctness, then for directory traffic."""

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
