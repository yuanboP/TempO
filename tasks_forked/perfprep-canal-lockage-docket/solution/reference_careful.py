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
    waiting = []
    for craft in cottage.held():
        if craft.pound_id != chamber.upstream_id:
            continue
        if craft.chamber_id is not None:
            continue
        if craft.beam_m > chamber.max_beam_m:
            continue
        if craft.draft_m > chamber.max_draft_m:
            continue
        waiting.append(craft)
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
print("applied careful")
