
"""Building a reference list."""

from .authority import UnknownKey
from .session import Session


def build(authority, keys):
    """The reference list for a document, resolved in one session."""
    session = Session(authority)
    out = []
    for key in keys:
        try:
            record = session.resolve(key)
        except UnknownKey:
            continue
        out.append((key, record.get("title", "")))
    return out


def authors_in(authority, keys):
    """Every author named by a document's citations, in first-seen order."""
    session = Session(authority)
    seen = []
    for key in keys:
        try:
            record = session.resolve(key)
        except UnknownKey:
            continue
        for author in record.get("authors", []):
            if author not in seen:
                seen.append(author)
    return seen
