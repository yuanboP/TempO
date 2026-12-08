"""The shape of a single line in the yard journal."""

VALID_KINDS = ("inspect", "treat", "requeen", "note")


def entry_for(hive, kind, inspector, season, note=""):
    """Build the journal line describing one hive."""
    if kind not in VALID_KINDS:
        raise ValueError("unknown journal kind: %r" % (kind,))
    return {
        "hive_id": hive.hive_id,
        "yard": hive.yard,
        "kind": kind,
        "inspector": inspector,
        "season": season,
        "note": note,
    }


def describe(entry):
    """Render a journal line the way the printed yard book shows it."""
    tail = " (%s)" % entry["note"] if entry["note"] else ""
    return "%s/%s %s by %s%s" % (
        entry["yard"],
        entry["hive_id"],
        entry["kind"],
        entry["inspector"],
        tail,
    )
