"""Line parsing for loglens."""

from collections import namedtuple
from datetime import datetime

LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")

Entry = namedtuple("Entry", "ts service level message")


def parse_line(line):
    """Parse one log line into an Entry, or return None if it is malformed."""
    parts = line.rstrip("\n").split(" ", 3)
    if len(parts) < 3:
        return None
    stamp, service, level = parts[0], parts[1], parts[2]
    message = parts[3] if len(parts) == 4 else ""
    if level not in LEVELS:
        return None
    try:
        ts = datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    return Entry(ts, service, level, message)


def iter_entries(path):
    """Yield each well-formed Entry in the file at path."""
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            if not line.strip():
                continue
            entry = parse_line(line)
            if entry is not None:
                yield entry
