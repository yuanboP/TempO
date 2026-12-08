"""One-off notes jotted at a single stand."""

from .entries import entry_for


def record_swarm_note(journal, hive, inspector, season, text):
    """Write a single note about one hive."""
    return journal.post(entry_for(hive, "note", inspector, season, text))


def record_absconded(journal, hive, inspector, season):
    """Write a single note saying a colony has absconded."""
    return journal.post(entry_for(hive, "note", inspector, season, "absconded"))
