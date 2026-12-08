from dataclasses import dataclass


@dataclass(frozen=True)
class Withy:
    bed: str
    cut_year: int
    length_cm: int
    girth_mm: int
    colour: str
    stool: str
