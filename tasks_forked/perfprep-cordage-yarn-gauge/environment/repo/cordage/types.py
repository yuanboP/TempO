from dataclasses import dataclass


@dataclass(frozen=True)
class Berth:
    name: str
    hook_span_cm: int
    stilling_turn: int
    lay: str


@dataclass(frozen=True)
class FibreGrade:
    name: str
    twist_allowance: float


@dataclass(frozen=True)
class Coil:
    tag: str
    strands: int
    length_m: float
    circumference_mm: int
    fibre: str = "hemp"


@dataclass(frozen=True)
class ProofTicket:
    coil_tag: str
    load_kn: float
    held: bool
    jenny_serial: str


@dataclass(frozen=True)
class EyeSplice:
    coil_tag: str
    throat_cm: int
    jenny_serial: str


@dataclass(frozen=True)
class ParcelJob:
    coil_tag: str
    turns: int
    jenny_serial: str


@dataclass(frozen=True)
class YarnSample:
    tag: str
    diameter_mm: float
    fibre: str = "hemp"


@dataclass(frozen=True)
class YarnGauge:
    tag: str
    diameter_mm: float
    twist_residual: float
    jenny_serial: str


@dataclass(frozen=True)
class HawserOrder:
    number: str
    alley_id: str
    coils: tuple
