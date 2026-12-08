from dataclasses import dataclass, field


@dataclass(eq=False)
class Pipe:
    name: str
    length: float
    diameter: float
    mouths: int = 1


@dataclass(eq=False)
class Rank:
    name: str
    members: list = field(default_factory=list)


@dataclass(eq=False)
class Stop:
    name: str
    members: list = field(default_factory=list)


@dataclass(eq=False)
class Chest:
    name: str
    members: list = field(default_factory=list)


@dataclass(eq=False)
class Division:
    name: str
    members: list = field(default_factory=list)


@dataclass(eq=False)
class Gallery:
    name: str
    members: list = field(default_factory=list)


@dataclass(eq=False)
class Loft:
    name: str
    members: list = field(default_factory=list)
