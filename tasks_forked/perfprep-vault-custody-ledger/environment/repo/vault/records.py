"""Value types held by the vault."""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class Leaf:
    """A single sealed record inside a bundle."""

    leaf_id: str
    bundle_id: str
    custodian: str
    body: bytes
    stamped_at: int

    def weight(self) -> int:
        return len(self.body)


@dataclass(frozen=True)
class Bundle:
    """A named group of leaves that are sealed together."""

    bundle_id: str
    label: str
    leaf_ids: Tuple[str, ...]

    def size(self) -> int:
        return len(self.leaf_ids)
