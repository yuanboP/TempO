from dataclasses import dataclass


@dataclass(frozen=True)
class Gauge:
    """Bay layout for a crystallizing tray."""

    rows: int
    cols: int
    bay: float
    fall: float
    lip: float
    camber: float

    def __post_init__(self):
        if self.rows < 1 or self.cols < 1:
            raise ValueError("gauge needs at least one bay")
        if self.bay <= 0:
            raise ValueError("bay must be positive")


def default_gauge():
    return Gauge(rows=6, cols=8, bay=1.25, fall=0.45, lip=0.18, camber=0.03)
