from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class Rack:
    rack_id: str
    mesh_mm: int
    twine: str
    holes: int
    tow_hole_limit: int
    tar_cured: bool
    panels: int
    species: str
    loft_bay: str

    def to_record(self):
        return asdict(self)

    @classmethod
    def from_record(cls, rec):
        return cls(
            rack_id=str(rec["rack_id"]),
            mesh_mm=int(rec["mesh_mm"]),
            twine=str(rec["twine"]),
            holes=int(rec["holes"]),
            tow_hole_limit=int(rec["tow_hole_limit"]),
            tar_cured=bool(rec["tar_cured"]),
            panels=int(rec["panels"]),
            species=str(rec["species"]),
            loft_bay=str(rec["loft_bay"]),
        )


def parse_twine(spec):
    """Parse a twine mark such as '210/24' into (denier, ply)."""
    if not spec or "/" not in spec:
        raise ValueError(f"twine mark {spec!r} is not denier/ply")
    left, right = spec.split("/", 1)
    return int(left), int(right)
