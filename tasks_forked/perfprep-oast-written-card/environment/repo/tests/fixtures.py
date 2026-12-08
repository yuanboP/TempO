from oastdeck.folio import Folio
from oastdeck.types import HopLot

CASCADE_LATE = """
hold 4 at 62
ramp 1 to 54
hold 3 at 54
air 28
"""

CLUSTER_EARLY = """
hold 6 at 58
air 22
"""

FUGGLE_GENTLE = """
ramp 2 to 50
hold 5 at 50
air 18
"""


def sample_folio() -> Folio:
    return Folio(
        {
            "cascade-late": CASCADE_LATE,
            "cluster-early": CLUSTER_EARLY,
            "fuggle-gentle": FUGGLE_GENTLE,
        }
    )


def lot(ticket: str, variety: str = "Cascade", wet: float = 240.0, m: float = 78.0) -> HopLot:
    return HopLot(ticket_no=ticket, variety=variety, wet_kg=wet, moisture_in=m)
