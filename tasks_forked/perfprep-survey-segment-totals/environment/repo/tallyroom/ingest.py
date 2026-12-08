"""Loading a wave of responses and appending late ones."""

from .table import ResponseTable


def load_wave(codebook, records, columns):
    """Build a table from a list of dict-shaped responses."""
    data = {name: [record.get(name, "") for record in records] for name in columns}
    return ResponseTable(codebook, data)


def append_response(table, record):
    """Append one late response, keeping every column the table already has."""
    table.append_row(record)
    return table


def describe_response(codebook, record, columns):
    """Human-readable coding of a single response, for the review screen."""
    lines = []
    for name in columns:
        lines.append("%s: %s" % (name, codebook.label_of(record.get(name, ""))))
    return "\n".join(lines)


def flagged_as(codebook, record, column, label):
    """Whether one response was coded to a particular label."""
    return codebook.label_of(record.get(column, "")) == label
