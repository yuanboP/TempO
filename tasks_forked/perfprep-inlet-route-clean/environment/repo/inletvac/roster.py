"""Ward books and the city inlet catalog."""

from inletvac.types import Inlet


def _inlet(asset_id, ward, grate_type, depth_cm, last_debris_kg):
    return Inlet(
        asset_id=asset_id,
        ward=ward,
        grate_type=grate_type,
        depth_cm=depth_cm,
        last_debris_kg=last_debris_kg,
    )


class Catalog:
    """Lookup table of catch basins the city maintains."""

    def __init__(self, inlets):
        self._by_id = {i.asset_id: i for i in inlets}
        self._all = list(inlets)

    def get(self, asset_id):
        try:
            return self._by_id[asset_id]
        except KeyError:
            raise KeyError(f"no inlet {asset_id!r}") from None

    def by_ward(self, ward):
        return [i for i in self._all if i.ward == ward]

    def wards(self):
        seen = []
        for inlet in self._all:
            if inlet.ward not in seen:
                seen.append(inlet.ward)
        return seen

    def __len__(self):
        return len(self._all)

    @classmethod
    def sample(cls):
        """A small city book used by tests and the yard tablet."""
        rows = []
        specs = (
            ("north", "curb", 90, 12.0),
            ("north", "grate", 110, 18.5),
            ("north", "combo", 140, 22.0),
            ("north", "grate", 80, 9.5),
            ("north", "curb", 100, 14.0),
            ("north", "combo", 125, 16.5),
            ("north", "grate", 95, 11.0),
            ("north", "curb", 105, 13.25),
            ("south", "grate", 120, 20.0),
            ("south", "curb", 85, 8.0),
            ("south", "combo", 150, 27.5),
            ("south", "grate", 100, 15.0),
            ("south", "curb", 70, 6.5),
            ("south", "combo", 130, 19.0),
            ("south", "grate", 115, 17.25),
            ("south", "curb", 90, 10.5),
            ("east", "combo", 160, 30.0),
            ("east", "grate", 90, 12.75),
            ("east", "curb", 75, 7.0),
            ("east", "grate", 135, 21.0),
            ("east", "combo", 145, 24.5),
            ("east", "curb", 88, 9.0),
            ("east", "grate", 102, 14.5),
            ("east", "combo", 118, 18.0),
        )
        for n, (ward, grate, depth, debris) in enumerate(specs, start=1):
            rows.append(
                _inlet(f"{ward[0].upper()}-{n:03d}", ward, grate, depth, debris)
            )
        return cls(rows)
