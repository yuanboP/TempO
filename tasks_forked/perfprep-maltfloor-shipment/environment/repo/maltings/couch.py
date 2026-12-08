from dataclasses import replace

from maltings.types import FloorError


def turn_heap(booth, mark):
    slate = booth.slate()
    lot = slate.by_mark(mark)
    if lot is None:
        raise FloorError("no lot {0}".format(mark))
    if lot.held:
        raise FloorError("held {0}".format(mark))
    if lot.stage not in ("steep", "couch"):
        raise FloorError("stage {0}".format(lot.stage))
    updated = replace(lot, stage="couch")
    booth.amend(updated)
    return updated
