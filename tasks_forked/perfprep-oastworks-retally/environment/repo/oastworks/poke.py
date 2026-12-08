from dataclasses import dataclass


@dataclass(eq=False)
class Poke:
    variety: str
    kg: float
    kiln_id: str
    cloth_no: int

    @property
    def tally(self):
        return read_tally(self)


def read_tally(poke):
    return poke.kiln_id + "/" + format(poke.cloth_no, "03d")
