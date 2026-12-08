"""Walking an inspection checklist over one hive."""

from .matching import frame_lookup, normalise_tag
from .models import InspectionNote

LOOKING_FOR = ("brood", "stores", "comb")


def inspect_hive(hive, checklist):
    """Turn a checklist into one note per line, in checklist order."""
    table = frame_lookup(hive)
    notes = []
    for item in checklist:
        frame = table.get(normalise_tag(item.tag))
        if frame is None:
            notes.append(InspectionNote(item.tag, "absent", "no such frame mounted"))
            continue
        notes.append(InspectionNote(item.tag, "seen", _detail(frame, item.looking_for)))
    return notes


def _detail(frame, looking_for):
    if looking_for == "stores":
        return "{} honey cells".format(frame.honey_cells)
    if looking_for == "comb":
        return "comb in its {} season".format(frame.comb_age + 1)
    return "{} brood cells".format(frame.brood_cells)


def absentees(hive, checklist):
    """Checklist tags that no mounted frame answers to."""
    table = frame_lookup(hive)
    return [item.tag for item in checklist if normalise_tag(item.tag) not in table]
