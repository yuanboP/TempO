"""Day-to-day loft work: certify bolts, cull yardage, spot-check a panel."""

from __future__ import annotations

from .cards import score_against_spec
from .cloth import Bolt, Panel
from .desk import LoftDesk
from .marks import empty_tally


def certify_bolt(desk: LoftDesk, card_name: str, bolt: Bolt) -> dict:
    card = desk.card(card_name)
    marks = [card.score(panel)["mark"] for panel in bolt.panels]
    tally = empty_tally()
    for mark in marks:
        tally[mark] += 1
    if tally["cull"] > 0:
        status = "held"
    elif tally["prime"] == len(marks) and marks:
        status = "passed"
    else:
        status = "noted"
    return {
        "ticket": bolt.ticket,
        "status": status,
        "tally": tally,
        "marks": marks,
    }


def reject_yardage(desk: LoftDesk, card_name: str, panels: list[Panel]) -> list[str]:
    card = desk.card(card_name)
    return [panel.tag for panel in panels if card.score(panel)["mark"] == "cull"]


def tally_marks(desk: LoftDesk, card_name: str, panels: list[Panel]) -> dict:
    card = desk.card(card_name)
    tally = empty_tally()
    for panel in panels:
        tally[card.score(panel)["mark"]] += 1
    return tally


def clerk_spot_check(spec: dict, panel: Panel) -> dict:
    """Desk clerk check of a single panel against a written card."""
    return score_against_spec(spec, panel)


def preview_guest_card(desk: LoftDesk, house_card: str, guest_spec: dict, panels: list[Panel]):
    raise NotImplementedError("preview_guest_card")
