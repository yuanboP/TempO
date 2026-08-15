import pathlib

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
