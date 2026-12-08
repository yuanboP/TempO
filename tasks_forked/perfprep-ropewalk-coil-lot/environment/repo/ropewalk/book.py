"""Yard book that records registered lays."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .specs import LaySpec, WalkPlan


class LayBook:
    def __init__(self) -> None:
        self.entries: list[dict] = []

    def record(self, spec: LaySpec, plan: WalkPlan) -> None:
        self.entries.append(
            {
                "yarn": spec.yarn.name,
                "strands": spec.strands,
                "twist": spec.twist_dir,
                "mark": plan.lay_mark,
                "pitch": plan.helix_pitch,
            }
        )

    def marks(self) -> list[str]:
        return [row["mark"] for row in self.entries]

    def __len__(self) -> int:
        return len(self.entries)
