#!/usr/bin/env python3
from pathlib import Path

Path("maltings/shipment.py").write_text(
    '''from maltings.types import FloorError, Sack, Shipment


def compose(booth, brief):
    sacks = []
    need = brief.quarters
    for lot in sorted(booth.lots(), key=lambda item: (item.kiln_pass, item.mark)):
        if lot.held:
            continue
        if lot.grade != brief.grade:
            continue
        if lot.moisture < brief.moisture_lo or lot.moisture > brief.moisture_hi:
            continue
        if brief.season is not None and lot.season != brief.season:
            continue
        take = min(lot.quarters, need)
        if take <= 0:
            continue
        sacks.append(Sack(lot.mark, take, lot.grade))
        need -= take
        if need == 0:
            break
    if need > 0:
        raise FloorError("cannot fill brief")
    return Shipment(brief.buyer, tuple(sacks))
'''
)
