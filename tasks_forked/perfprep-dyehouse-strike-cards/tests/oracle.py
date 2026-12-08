"""Grade write_strike_cards: correctness first, then folio-pull count."""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

ROOT = Path.cwd()
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

THRESHOLD = 3
WORKLOAD = 20


def _fail_correctness(exc: BaseException | None = None) -> None:
    if exc is not None:
        traceback.print_exception(type(exc), exc, exc.__traceback__, file=sys.stderr)
    print("FAIL(correctness)")
    raise SystemExit(0)


def functional_gate() -> None:
    from dyehouse.archive import pull_folio
    from dyehouse.folio import UnknownShade
    from dyehouse.kitchen import strike_card_for, write_strike_cards
    from dyehouse.types import Lot

    def L(ref: str, shade: str, kg: float, greige: str = "cotton") -> Lot:
        return Lot(ref=ref, shade=shade, weight_kg=kg, greige=greige)

    empty = write_strike_cards("mersey-mill", [])
    if empty != []:
        raise AssertionError(f"empty input must yield empty cards, got {empty!r}")

    lots = [
        L("A", "navy-22", 10.0),
        L("B", "sulphur-black", 5.0),
        L("C", "chrome-khaki", 4.0, "wool"),
        L("D", "vat-indigo", 8.0),
        L("E", "direct-sky", 2.0),
    ]
    cards = write_strike_cards("mersey-mill", lots)
    if len(cards) != 5:
        raise AssertionError(f"expected 5 cards, got {len(cards)}")
    if [c.lot_ref for c in cards] != ["A", "B", "C", "D", "E"]:
        raise AssertionError(f"order drifted: {[c.lot_ref for c in cards]}")

    folio = pull_folio("mersey-mill")
    for lot, card in zip(lots, cards):
        rec = folio.recipe(lot.shade)
        expected = strike_card_for(lot, rec)
        if card != expected:
            raise AssertionError(f"{lot.ref}: {card!r} != {expected!r}")

    if cards[0].aftertreat != "soap":
        raise AssertionError("reactive aftertreat")
    if cards[1].aftertreat != "rinse":
        raise AssertionError("sulfur aftertreat")
    if cards[2].aftertreat != "afterchrome":
        raise AssertionError("mordant aftertreat")
    if cards[0].liquor_l != 80.0:
        raise AssertionError(f"navy liquor {cards[0].liquor_l}")
    if cards[2].liquor_l != 48.0:
        raise AssertionError(f"khaki liquor {cards[2].liquor_l}")

    calder_lots = [L("N", "navy-22", 8.0)]
    calder = write_strike_cards("calder-works", calder_lots)
    rec = pull_folio("calder-works").recipe("navy-22")
    if calder != [strike_card_for(calder_lots[0], rec)]:
        raise AssertionError("calder-works must use that house folio")
    if calder[0].dyestuff == "reactive-navy-k":
        raise AssertionError("calder card used mersey dyestuff")

    try:
        write_strike_cards("mersey-mill", [L("Z", "no-such-shade", 1.0)])
    except UnknownShade as exc:
        if exc.shade != "no-such-shade":
            raise AssertionError(f"UnknownShade.shade={exc.shade!r}")
    else:
        raise AssertionError("unknown shade must raise UnknownShade")


def instrument_and_count() -> int:
    import dyehouse.archive as archive_mod
    from dyehouse.kitchen import write_strike_cards
    from dyehouse.types import Lot

    orig = archive_mod.pull_folio
    box = {"n": 0}

    def wrapped(house_id: str):
        box["n"] += 1
        return orig(house_id)

    archive_mod.pull_folio = wrapped
    for _name, mod in list(sys.modules.items()):
        if mod is None:
            continue
        try:
            bound = getattr(mod, "pull_folio", None)
        except Exception:
            continue
        if bound is orig:
            setattr(mod, "pull_folio", wrapped)

    shades = ["navy-22", "sulphur-black", "vat-indigo", "chrome-khaki", "direct-sky"]
    greige = {
        "navy-22": "cotton",
        "sulphur-black": "cotton",
        "vat-indigo": "linen",
        "chrome-khaki": "wool",
        "direct-sky": "viscose",
    }
    lots = [
        Lot(
            ref=f"W{i:02d}",
            shade=shades[i % len(shades)],
            weight_kg=2.0 + (i % 5),
            greige=greige[shades[i % len(shades)]],
        )
        for i in range(WORKLOAD)
    ]
    cards = write_strike_cards("mersey-mill", lots)
    if len(cards) != WORKLOAD:
        raise AssertionError(f"workload returned {len(cards)} cards")
    if [c.lot_ref for c in cards] != [f"W{i:02d}" for i in range(WORKLOAD)]:
        raise AssertionError("workload order drifted")
    return box["n"]


def main() -> None:
    try:
        functional_gate()
    except SystemExit:
        raise
    except BaseException as exc:
        _fail_correctness(exc)

    try:
        observed = instrument_and_count()
    except BaseException as exc:
        _fail_correctness(exc)

    print(f"observed={observed} threshold={THRESHOLD}")
    if observed <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
