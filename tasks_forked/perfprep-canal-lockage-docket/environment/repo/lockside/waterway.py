"""Fixtures for a flight of independent chambers."""

from typing import List, Tuple

from lockside.cottage import Cottage
from lockside.models import Chamber, Craft, Pound
from lockside.office import Office


def seed_flight(
    n_chambers: int = 12,
) -> Tuple[Office, Cottage, List[Chamber], List[Pound]]:
    """Record n chambers, each with its own upstream pound of craft.

    Every upstream pound holds six craft:
      - three that fit the chamber (hailed in name order a, b, c)
      - one too wide, one too deep, one already locked in
    """
    office = Office()
    chambers: List[Chamber] = []
    pounds: List[Pound] = []
    for i in range(n_chambers):
        up = Pound(id=f"P{i}U", name=f"pound-{i}-up", level_m=12.0)
        down = Pound(id=f"P{i}D", name=f"pound-{i}-down", level_m=9.0)
        pounds.extend([up, down])
        chamber = Chamber(
            id=f"K{i}",
            name=f"chamber-{i}",
            upstream_id=up.id,
            downstream_id=down.id,
            max_beam_m=4.0,
            max_draft_m=1.5,
            sill_m=8.0,
        )
        chambers.append(chamber)
        office.record(
            Craft(
                id=f"K{i}-a",
                name=f"Amber-{i}",
                beam_m=2.1,
                draft_m=0.9,
                pound_id=up.id,
                hailed_at=10 + i,
            )
        )
        office.record(
            Craft(
                id=f"K{i}-b",
                name=f"Bramble-{i}",
                beam_m=2.4,
                draft_m=1.1,
                pound_id=up.id,
                hailed_at=20 + i,
            )
        )
        office.record(
            Craft(
                id=f"K{i}-c",
                name=f"Clover-{i}",
                beam_m=3.0,
                draft_m=1.2,
                pound_id=up.id,
                hailed_at=30 + i,
            )
        )
        office.record(
            Craft(
                id=f"K{i}-w",
                name=f"Wide-{i}",
                beam_m=5.2,
                draft_m=1.0,
                pound_id=up.id,
                hailed_at=5 + i,
            )
        )
        office.record(
            Craft(
                id=f"K{i}-d",
                name=f"Deep-{i}",
                beam_m=2.0,
                draft_m=2.4,
                pound_id=up.id,
                hailed_at=6 + i,
            )
        )
        office.record(
            Craft(
                id=f"K{i}-x",
                name=f"Inside-{i}",
                beam_m=2.2,
                draft_m=1.0,
                pound_id=up.id,
                hailed_at=1 + i,
                chamber_id=chamber.id,
            )
        )
    cottage = Cottage(office)
    cottage.copy_from_office()
    return office, cottage, chambers, pounds
