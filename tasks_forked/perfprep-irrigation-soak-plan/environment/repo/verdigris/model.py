"""Value objects for the emitter network."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Emitter:
    """A single dripper hanging off a manifold."""

    tag: str
    zone: str
    nominal_lpm: float
    elevation_m: float = 0.0
    aliases: tuple = ()


@dataclass(frozen=True)
class Resolved:
    """An emitter together with what it actually delivers on its manifold."""

    emitter: Emitter
    effective_lpm: float


@dataclass
class Manifold:
    """A pressurised run feeding a set of emitters."""

    name: str
    inlet_kpa: float
    emitters: list = field(default_factory=list)

    def add(self, emitter):
        self.emitters.append(emitter)
        return emitter
