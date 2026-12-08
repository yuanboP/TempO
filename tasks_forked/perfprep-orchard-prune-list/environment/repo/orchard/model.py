"""Static description of an orchard block."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Tree:
    id: str
    position: int
    vigour: float
    age: int


@dataclass(frozen=True)
class Row:
    index: int
    aspect: float
    trees: List[Tree] = field(default_factory=list)


@dataclass(frozen=True)
class Block:
    key: str
    name: str
    prune_threshold: float
    rows: List[Row] = field(default_factory=list)

    def all_trees(self):
        for row in self.rows:
            for tree in row.trees:
                yield row, tree

    def tree_count(self):
        return sum(len(row.trees) for row in self.rows)
