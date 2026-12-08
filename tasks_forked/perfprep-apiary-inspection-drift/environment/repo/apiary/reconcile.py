"""Matching last inspection's sheet against the one just written."""

from dataclasses import dataclass
from typing import List, Tuple

from .frames import sort_by_slot
from .slots import Placement, frame_at_tag


@dataclass(frozen=True)
class Reconciliation:
    """The difference between two consecutive sheets for one hive body."""

    added: List[str]
    removed: List[str]
    moved: List[Tuple[str, int, int]]

    def is_quiet(self):
        return not (self.added or self.removed or self.moved)


def reconcile_inspection(previous, incoming):
    """Compare the previous sheet with ``incoming`` and describe the change."""
    before = Placement(previous)
    after = Placement(incoming)

    added = []
    moved = []
    for frame in sort_by_slot(incoming):
        prior = before.find(frame.tag)
        if prior is None:
            added.append(frame.tag)
        elif prior.slot != frame.slot:
            moved.append((frame.tag, prior.slot, frame.slot))

    removed = []
    for frame in sort_by_slot(previous):
        if not after.holds(frame.tag):
            removed.append(frame.tag)

    return Reconciliation(added=added, removed=removed, moved=moved)


def relocated_tags(previous, incoming):
    """Tags that survived the inspection but changed slot."""
    before = Placement(previous)
    out = []
    for frame in sort_by_slot(incoming):
        prior = before.find(frame.tag)
        if prior is not None and prior.slot != frame.slot:
            out.append(frame.tag)
    return out


def vacated_slots(previous, incoming):
    """Slots that held a frame last time and hold nothing now."""
    after = Placement(incoming)
    still_used = set(after.occupied_slots())
    return sorted(f.slot for f in previous if f.slot not in still_used)


def ripened_tags(previous, incoming):
    """Tags whose comb turned into honey since the previous sheet."""
    before = Placement(previous)
    out = []
    for frame in sort_by_slot(incoming):
        prior = before.find(frame.tag)
        if prior is not None and prior.comb != "honey" and frame.comb == "honey":
            out.append(frame.tag)
    return out


def slot_last_time(previous, tag):
    """The slot ``tag`` occupied on the previous sheet, or ``None``."""
    prior = frame_at_tag(previous, tag)
    return None if prior is None else prior.slot


def carried_weight(previous, tag):
    """The weight recorded for ``tag`` on the previous sheet, or ``0``."""
    prior = frame_at_tag(previous, tag)
    return 0 if prior is None else prior.weight_g
