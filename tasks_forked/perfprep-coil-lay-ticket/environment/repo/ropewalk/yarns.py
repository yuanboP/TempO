from dataclasses import dataclass


TWISTS = frozenset({"S", "Z"})


@dataclass(frozen=True)
class Yarn:
    """One yarn presented to the jack: fibre, linear density, twist hand."""

    fiber: str
    tex: int
    twist: str

    def __post_init__(self):
        fiber = str(self.fiber).strip().lower()
        if not fiber:
            raise ValueError("fiber is required")
        tex = int(self.tex)
        if tex <= 0:
            raise ValueError("tex must be positive")
        twist = str(self.twist).strip().upper()
        if twist not in TWISTS:
            raise ValueError("twist must be S or Z")
        object.__setattr__(self, "fiber", fiber)
        object.__setattr__(self, "tex", tex)
        object.__setattr__(self, "twist", twist)


class UnlaidYarn(LookupError):
    """Raised when no row on the lay table covers a yarn."""

    def __init__(self, yarn):
        self.yarn = yarn
        super().__init__(f"no lay row for {yarn.fiber} {yarn.tex}tex")
