
"""Turning records into lines."""


def line(record, owner):
    """One record, with its owner's name."""
    name = owner.get("name", "?") if isinstance(owner, dict) else "?"
    return f"{record.id}: {record.fields.get('title', '')} [{name}]"


def rendered(client, record):
    """One record, with the entity its first reference names."""
    owner = client.get(record.refs[0], None) if record.refs else None
    return line(record, owner)


def header(records):
    """A heading for a list of records."""
    return f"{len(records)} records"


def titles(records):
    """Just the titles, in order."""
    return [record.fields.get("title", "") for record in records]
