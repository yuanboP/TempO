#!/usr/bin/env python3
from pathlib import Path

Path("lockside/docket.py").write_text(
    '''"""Lockage docket for a chamber on this watch."""

from dataclasses import dataclass
from typing import List

from lockside.cottage import Cottage
from lockside.models import Chamber
from lockside.office import Office


@dataclass
class DocketEntry:
    craft_id: str
    chamber_id: str
    direction: str


def build_docket(
    chamber: Chamber, office: Office, cottage: Cottage
) -> List[DocketEntry]:
    waiting = [
        craft
        for craft in office.list_craft(chamber.upstream_id)
        if craft.chamber_id is None
        and craft.beam_m <= chamber.max_beam_m
        and craft.draft_m <= chamber.max_draft_m
    ]
    waiting.sort(key=lambda c: (c.hailed_at, c.id))
    return [
        DocketEntry(
            craft_id=craft.id,
            chamber_id=chamber.id,
            direction="descend",
        )
        for craft in waiting
    ]
'''
)
print("applied naive")
