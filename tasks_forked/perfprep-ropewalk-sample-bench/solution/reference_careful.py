from pathlib import Path

Path("ropewalk/bench.py").write_text(
    '''"""The walk itself: standing lays and coil checks."""

from __future__ import annotations

from typing import Dict, Iterable, List, Mapping, Tuple

from ropewalk.catalog import parse_catalog
from ropewalk.coil import Coil
from ropewalk.lay import LaySpec
from ropewalk.order import WorkOrder


class Bench:
    """A ropewalk bench holding named standing lays."""

    def __init__(self) -> None:
        self.lays: Dict[str, LaySpec] = {}
        self._samples: Dict[str, LaySpec] = {}

    def register_lay(self, name: str, diagram: str) -> LaySpec:
        spec = LaySpec(name, diagram)
        self.lays[spec.name] = spec
        return spec

    def load_catalog(self, entries: Iterable[Tuple[str, str]]) -> None:
        for name, diagram in entries:
            self.register_lay(name, diagram)

    def load_catalog_text(self, text: str) -> None:
        self.load_catalog(parse_catalog(text))

    def drop_lay(self, name: str) -> None:
        del self.lays[name]

    def known_lays(self) -> List[str]:
        return sorted(self.lays)

    def check_coil(self, name: str, coil: Coil) -> bool:
        return self.lays[name].matcher.accepts(coil.sequence)

    def adopt_order(self, order: WorkOrder) -> None:
        self.lays[order.ref] = order.spec

    def inspect_order(self, order: WorkOrder, coil: Coil) -> bool:
        return order.inspect(coil)

    def check_many(self, name: str, coils: Iterable[Coil]) -> List[bool]:
        matcher = self.lays[name].matcher
        return [matcher.accepts(coil.sequence) for coil in coils]

    def mount_samples(self, mapping: Mapping[str, str]) -> None:
        mounted: Dict[str, LaySpec] = {}
        for name, diagram in dict(mapping).items():
            mounted[name] = LaySpec(name, diagram)
        self._samples = mounted

    def grade_coil(self, coil: Coil) -> Dict[str, bool]:
        out: Dict[str, bool] = {}
        for name, spec in self._samples.items():
            out[name] = spec.matcher.accepts(coil.sequence)
        return out
'''
)
