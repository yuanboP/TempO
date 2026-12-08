"""Yard walks."""

from .entries import entry_for


def record_inspection_round(journal, hives, inspector, season, note=""):
    """Walk a yard and write a line for every hive standing in it."""
    seen = []
    for hive in hives:
        journal.add(entry_for(hive, "inspect", inspector, season, note))
        seen.append(hive.hive_id)
    journal.flush()
    return seen


def record_frame_audit(journal, hives, inspector, season, minimum=8):
    """Write a line for every hive running short of drawn frames."""
    short = []
    for hive in hives:
        if hive.frames >= minimum:
            continue
        journal.add(
            entry_for(hive, "inspect", inspector, season, "frames=%d" % hive.frames)
        )
        short.append(hive.hive_id)
    journal.flush()
    return short


def record_unmarked_queens(journal, hives, inspector, season):
    """Write a line for every hive whose queen was found unmarked."""
    unmarked = []
    for hive in hives:
        if hive.marked:
            continue
        journal.add(entry_for(hive, "inspect", inspector, season, "queen unmarked"))
        unmarked.append(hive.hive_id)
    journal.flush()
    return unmarked
