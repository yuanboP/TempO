
"""Inline citation rendering."""

from .authority import UnknownKey


def lookup(authority, key):
    """One record from the authority."""
    return authority.ask(key)


def render(key, record):
    """The inline form of one citation."""
    authors = record.get("authors", [])
    lead = authors[0].split()[-1] if authors else "Anon"
    return f"({lead} {record.get('year', 'n.d.')})"


def render_one(authority, key):
    """The inline form of one citation, resolved now."""
    return render(key, lookup(authority, key))
