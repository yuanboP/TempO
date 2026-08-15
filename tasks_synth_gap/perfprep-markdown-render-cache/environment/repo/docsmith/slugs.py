"""URL slug helpers."""

import re


def slugify(text):
    """Reduce text to a lowercase hyphenated slug."""
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
