from dataclasses import replace

from maltings.types import FloorError


def load_pass(booth, mark, pass_no):
    if pass_no < 1:
        raise FloorError("kiln pass must be at least 1")
    slate = booth.slate()
    lot = slate.by_mark(mark)
    if lot is None:
        raise FloorError("no lot {0}".format(mark))
    if lot.held:
        raise FloorError("held {0}".format(mark))
    if lot.stage not in ("couch", "kiln"):
        raise FloorError("stage {0}".format(lot.stage))
    updated = replace(lot, stage="kiln", kiln_pass=pass_no)
    booth.amend(updated)
    return updated
