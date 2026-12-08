from oastworks.clerk import FloorClerk
from oastworks.rail import find_poke
from oastworks.tray import CoolingTray


def restack(tray, tallies):
    clerk = FloorClerk(tray)
    ordered = []
    for mark in tallies:
        poke = clerk.claim(mark)
        if poke is not None:
            ordered.append(poke)
    return ordered


def transfer(src, dest, tallies):
    clerk = FloorClerk(src)
    moved = []
    for mark in tallies:
        poke = clerk.claim(mark)
        if poke is not None:
            moved.append(poke)
    src.reload(clerk.unclaimed())
    dest.reload(list(dest.pokes) + moved)
    return moved


def cull_spent(tray, spent_tallies):
    clerk = FloorClerk(tray)
    culled = []
    for mark in spent_tallies:
        poke = clerk.claim(mark)
        if poke is not None:
            culled.append(poke)
    tray.reload(clerk.unclaimed())
    return culled


def merge_trays(left, right):
    clerk_right = FloorClerk(right)
    overlay = {}
    for mark in list(right.tally_slate().keys()):
        poke = clerk_right.claim(mark)
        if poke is not None:
            overlay[mark] = poke

    clerk_left = FloorClerk(left)
    combined = []
    seen = set()
    for mark in list(left.tally_slate().keys()):
        poke = clerk_left.claim(mark)
        if poke is None:
            continue
        if mark in overlay:
            combined.append(overlay[mark])
        else:
            combined.append(poke)
        seen.add(mark)

    for mark, poke in overlay.items():
        if mark not in seen:
            combined.append(poke)
    return CoolingTray(combined, bay=left.bay)


def relabel_one(tray, old_tally, new_kiln, new_cloth):
    poke = find_poke(tray.pokes, old_tally)
    if poke is None:
        return None
    poke.kiln_id = new_kiln
    poke.cloth_no = new_cloth
    tray.reload(tray.pokes)
    return poke
