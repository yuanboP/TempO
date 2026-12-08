"""The shop itself: everything a binder does to a gathering in one place."""

from typing import List

from .manifest import bulk_line, cover_line, docket_lines, leaf_marker
from .models import Gathering, Volume
from .sealing import SealRegistry, blend


class Bindery:
    """A bench with its own seal registry."""

    def __init__(self, name: str = "bench-1") -> None:
        self.name = name
        self.seals = SealRegistry()

    def spine_marker(self, gathering: Gathering) -> str:
        return blend(self.seals.seal(gathering), "spine")

    def title_marker(self, gathering: Gathering) -> str:
        return leaf_marker(gathering, gathering.leaves[0])

    def wrap_label(self, gathering: Gathering) -> str:
        return cover_line(gathering)

    def docket(self, gathering: Gathering) -> List[str]:
        return docket_lines(self.seals.seal(gathering), gathering)

    def bulk_note(self, gathering: Gathering) -> str:
        return bulk_line(self.seals.seal(gathering), gathering)

    def matches(self, gathering: Gathering, seal: str) -> bool:
        return self.seals.seal(gathering) == seal

    def volume_marker(self, volume: Volume) -> str:
        marker = volume.title
        for gathering in volume.gatherings:
            marker = blend(self.seals.seal(gathering), marker)
        return marker
