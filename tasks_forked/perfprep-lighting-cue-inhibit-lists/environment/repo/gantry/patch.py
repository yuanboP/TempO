"""The rig description and the slot tables a show is played against."""

from dataclasses import dataclass, field

from . import naming


@dataclass(frozen=True)
class Fixture:
    designation: str
    universe: int
    channel: int
    footprint: int = 1
    kind: str = "generic"


@dataclass
class Rig:
    fixtures: list = field(default_factory=list)

    def add(self, fixture):
        self.fixtures.append(fixture)
        return self

    def __len__(self):
        return len(self.fixtures)

    def __iter__(self):
        return iter(self.fixtures)


@dataclass(frozen=True)
class SlotTables:
    by_label: dict
    by_address: dict


def compile_slots(rig):
    """Fold a rig into slot tables keyed by canonical label and by address."""
    by_label = {}
    by_address = {}
    for slot, fixture in enumerate(rig.fixtures):
        by_label[naming.normalize(fixture.designation)] = slot
        for offset in range(fixture.footprint):
            by_address[(fixture.universe, fixture.channel + offset)] = slot
    return SlotTables(by_label, by_address)


class PatchBook:
    """A patched rig, ready for cue playback."""

    def __init__(self, rig):
        self.rig = rig
        self._tables = compile_slots(rig)

    def slot_of(self, label):
        return self._tables.by_label.get(label)

    def slot_at(self, universe, channel):
        return self._tables.by_address.get((universe, channel))

    def designation_of(self, slot):
        return self.rig.fixtures[slot].designation

    def blank_state(self):
        return [0] * len(self.rig)

    def __len__(self):
        return len(self.rig)
