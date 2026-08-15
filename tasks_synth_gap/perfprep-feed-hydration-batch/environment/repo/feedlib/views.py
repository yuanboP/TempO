"""Display shapes for feed entries."""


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
