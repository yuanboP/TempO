"""Heats as they come back from the spectrometer."""

from dataclasses import dataclass, field


@dataclass
class Heat:
    heat_id: str
    assay: dict = field(default_factory=dict)

    @classmethod
    def from_row(cls, row):
        assay = {key: value for key, value in row.items() if key != "heat_id"}
        return cls(row["heat_id"], assay)

    def with_element(self, name, value):
        merged = dict(self.assay)
        merged[name] = value
        return Heat(self.heat_id, merged)


def read_rows(rows):
    return [Heat.from_row(row) for row in rows]
