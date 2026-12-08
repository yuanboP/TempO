from dataclasses import replace

from maltings.types import FloorError


def start_steep(booth, mark, hours):
    if hours <= 0:
        raise FloorError("steep hours must be positive")
    slate = booth.slate()
    lot = slate.by_mark(mark)
    if lot is None:
        raise FloorError("no lot {0}".format(mark))
    if lot.held:
        raise FloorError("held {0}".format(mark))
    if lot.stage != "raw":
        raise FloorError("stage {0}".format(lot.stage))
    updated = replace(lot, stage="steep")
    booth.amend(updated)
    return updated
