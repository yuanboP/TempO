"""The paper haulage manifest that travels with a moved hive."""

from .records import relocation_record

WIDTH = 46


def _line(label, value):
    return "%-14s %s" % (label + ":", value)


def render_manifest(relocation):
    """A single hive's movement note, as the hauler wants it."""
    record = relocation_record(relocation)
    lines = [
        "HAULAGE MANIFEST".center(WIDTH),
        "-" * WIDTH,
        _line("Movement", record["ref"]),
        _line("Hive", record["hive"]),
        _line("From yard", record["from_yard"]),
        _line("To yard", record["to_yard"]),
        _line("Moved on", record["on"]),
        _line("Hauler", record["hauler"]),
        _line("Receipt", relocation.receipt or "not lodged"),
    ]
    return "\n".join(lines)


def render_run(relocations):
    """One sheet per hive on a haulage run."""
    return ("\n\n" + "=" * WIDTH + "\n\n").join(
        render_manifest(relocation) for relocation in relocations
    )
