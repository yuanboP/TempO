"""Plain records passed around the package."""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Berth:
    """A single berth on the quay wall."""

    code: str
    length_m: float
    draft_m: float
    services: tuple = ()
    fender_class: str = "standard"


@dataclass(frozen=True)
class CallRequest:
    """A vessel asking for a place on the wall."""

    vessel: str
    loa_m: float
    draft_m: float
    needs: tuple = ()
    arrival: int = 0
    requested_berth: str = None


@dataclass(frozen=True)
class Assignment:
    """The outcome for one call request."""

    vessel: str
    berth_code: str
    note: str


def requests_from_rows(rows):
    """Build call requests from a sequence of mappings."""
    out = []
    for row in rows:
        out.append(
            CallRequest(
                vessel=row["vessel"],
                loa_m=float(row["loa_m"]),
                draft_m=float(row["draft_m"]),
                needs=tuple(row.get("needs", ())),
                arrival=int(row.get("arrival", 0)),
                requested_berth=row.get("requested_berth"),
            )
        )
    return out
