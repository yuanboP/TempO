#!/usr/bin/env python3
from pathlib import Path

Path("maltings/shipment.py").write_text(
    '''from maltings.types import FloorError, Sack, Shipment


def compose(booth, brief):
    slate = booth.slate()
    matching = []
    for lot in slate.posted():
        if lot.held:
            continue
        if lot.grade != brief.grade:
            continue
        if lot.moisture < brief.moisture_lo:
            continue
        if lot.moisture > brief.moisture_hi:
            continue
        if brief.season is not None and lot.season != brief.season:
            continue
        matching.append(lot)
    matching.sort(key=lambda item: (item.kiln_pass, item.mark))
    sacks = []
    need = brief.quarters
    for lot in matching:
        if need <= 0:
            break
        take = min(lot.quarters, need)
        if take <= 0:
            continue
        sacks.append(Sack(lot.mark, take, lot.grade))
        need -= take
    if need > 0:
        raise FloorError("cannot fill brief")
    return Shipment(brief.buyer, tuple(sacks))
'''
)
