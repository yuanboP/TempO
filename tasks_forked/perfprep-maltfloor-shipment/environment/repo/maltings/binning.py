from dataclasses import replace

from maltings.types import FloorError


def house_bin(booth, mark):
    slate = booth.slate()
    lot = slate.by_mark(mark)
    if lot is None:
        raise FloorError("no lot {0}".format(mark))
    if lot.held:
        raise FloorError("held {0}".format(mark))
    if lot.stage != "kiln":
        raise FloorError("stage {0}".format(lot.stage))
    if lot.kiln_pass < 1:
        raise FloorError("unkilned {0}".format(mark))
    updated = replace(lot, stage="bin")
    booth.amend(updated)
    return updated
