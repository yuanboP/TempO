"""Title slugging."""

import re


def slugify(title):
    """Turn a title into a filesystem-safe slug."""
    slug = re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "untitled"
