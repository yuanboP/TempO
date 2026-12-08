from dataclasses import dataclass


@dataclass(frozen=True)
class Wind:
    knots: float
    point: str

    def __post_init__(self):
        if self.knots < 0:
            raise ValueError("knots must be non-negative")
        if self.point not in {"close", "beam", "broad", "run"}:
            raise ValueError("point must be close, beam, broad, or run")
