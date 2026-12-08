from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

from .fibres import check_fibre

VALID_LAYS = ("right", "left", "cable")


def check_lay(lay):
    if lay not in VALID_LAYS:
        raise ValueError("unknown lay: %r" % (lay,))
    return lay


@dataclass(frozen=True)
class Yarn:
    tag: str
    fibre: str
    denier: int
    wrap: Optional[str] = None

    def __post_init__(self):
        if not self.tag or not str(self.tag).strip():
            raise ValueError("yarn tag is required")
        check_fibre(self.fibre)
        if int(self.denier) <= 0:
            raise ValueError("denier must be positive")
        object.__setattr__(self, "denier", int(self.denier))


@dataclass(frozen=True)
class Ticket:
    tag: str
    hawser_id: str
    fibre: str
    wrap: Optional[str]
    lay: str


@dataclass(frozen=True)
class Payload:
    yarns: Tuple[Yarn, ...]
    lay: str

    def __post_init__(self):
        check_lay(self.lay)
        yarns = tuple(self.yarns)
        if not yarns:
            raise ValueError("payload needs at least one yarn")
        for yarn in yarns:
            if not isinstance(yarn, Yarn):
                raise TypeError("payload yarns must be Yarn")
        object.__setattr__(self, "yarns", yarns)


def as_yarn_seq(yarns: Sequence[Yarn]) -> Tuple[Yarn, ...]:
    return tuple(yarns)
