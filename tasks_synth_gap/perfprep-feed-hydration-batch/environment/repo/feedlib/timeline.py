"""Ordering and summary helpers for a member's home feed."""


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
