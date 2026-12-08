from dataclasses import replace

from maltings.types import FloorError


def place_hold(booth, mark):
    slate = booth.slate()
    lot = slate.by_mark(mark)
    if lot is None:
        raise FloorError("no lot {0}".format(mark))
    if lot.held:
        raise FloorError("already held {0}".format(mark))
    updated = replace(lot, held=True)
    booth.amend(updated)
    return updated


def lift_hold(booth, mark):
    slate = booth.slate()
    lot = slate.by_mark(mark)
    if lot is None:
        raise FloorError("no lot {0}".format(mark))
    if not lot.held:
        raise FloorError("not held {0}".format(mark))
    updated = replace(lot, held=False)
    booth.amend(updated)
    return updated
