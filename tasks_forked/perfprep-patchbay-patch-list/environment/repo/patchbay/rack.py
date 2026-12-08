"""Rack geometry: modules, the jacks bolted to them, and jack labels."""

from dataclasses import dataclass


def normalize_label(label):
    """Canonical form of a jack label."""
    return " ".join(str(label).strip().lower().split())


@dataclass(frozen=True)
class Jack:
    label: str
    kind: str
    signal: str

    def __post_init__(self):
        if self.kind not in ("in", "out"):
            raise ValueError("jack kind must be 'in' or 'out', got %r" % (self.kind,))
        if self.signal not in ("audio", "cv", "gate"):
            raise ValueError("unknown signal type %r" % (self.signal,))


@dataclass(frozen=True)
class Module:
    slot: int
    name: str
    jacks: tuple

    def jack_labels(self):
        return [normalize_label(j.label) for j in self.jacks]


@dataclass(frozen=True)
class JackRef:
    slot: int
    module: str
    jack: Jack

    @property
    def kind(self):
        return self.jack.kind

    @property
    def signal(self):
        return self.jack.signal


class Rack:
    """A row of modules. Every edit produces a new rack with a new revision."""

    def __init__(self, name, modules=(), revision=0):
        self.name = name
        self.modules = tuple(modules)
        self.revision = revision

    def fingerprint(self):
        return (self.name, self.revision)

    def with_module(self, module):
        return Rack(self.name, self.modules + (module,), self.revision + 1)

    def without_slot(self, slot):
        kept = tuple(m for m in self.modules if m.slot != slot)
        return Rack(self.name, kept, self.revision + 1)

    def slot_count(self):
        return len(self.modules)

    def __repr__(self):
        return "Rack(%r, %d modules, rev %d)" % (self.name, len(self.modules), self.revision)
