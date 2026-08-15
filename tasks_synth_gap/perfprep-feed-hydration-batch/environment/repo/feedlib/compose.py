"""Validation for outgoing posts."""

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
