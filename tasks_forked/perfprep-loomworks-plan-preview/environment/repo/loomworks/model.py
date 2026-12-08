"""Value types for warp frames and mounting plans."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Pick:
    """A single pick lifted by a strand on a named shaft."""

    row: int
    shaft: str


@dataclass
class Strand:
    """A warp strand mounted on a frame at a fixed position."""

    handle: str
    position: int
    tension: int
    picks: tuple = ()


@dataclass(frozen=True)
class Spec:
    """A requested strand in a mounting plan.

    ``supersedes`` names the handle this spec takes over from when the loom
    crew renames a strand between runs.
    """

    handle: str
    tension: int
    shaft: str = "A"
    supersedes: str = ""


@dataclass
class Frame:
    """A loom frame holding mounted strands."""

    name: str
    strands: list = field(default_factory=list)

    def sorted_strands(self):
        return sorted(self.strands, key=lambda strand: strand.position)


@dataclass
class Plan:
    """An ordered set of specs to mount on a frame."""

    label: str
    specs: list = field(default_factory=list)
