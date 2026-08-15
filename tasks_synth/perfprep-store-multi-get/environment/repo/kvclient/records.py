
"""Records and the entities they reference."""


class Record:
    """One record: an id, some fields, and the ids it points at."""

    def __init__(self, record_id, fields=None, refs=()):
        self.id = record_id
        self.fields = dict(fields or {})
        self.refs = tuple(refs)

    def __repr__(self):
        return f"Record({self.id!r})"


def referenced_ids(records):
    """Every entity id these records point at, in first-seen order."""
    seen = []
    for record in records:
        for ref in record.refs:
            if ref not in seen:
                seen.append(ref)
    return seen


def warm(client, records):
    """Pre-load every referenced entity."""
    return client.transport.fetch(referenced_ids(records))
