"""Clerk slips issued against a press shift."""

from corkmill.stopper import Stopper


def lot_tag(stopper: Stopper) -> str:
    return "%s:%s" % (stopper.stand_id, stopper.mark)
