import sys
import traceback

THRESHOLD = 4
WORKLOAD = 20
SCRAWL = "hold 5 at 61\nramp 1 to 52\nhold 2 at 52\nair 26"


def fail_correctness(msg: str) -> None:
    print(f"FAIL(correctness)")
    print(msg)
    sys.exit(0)


def functional_gate() -> None:
    from oastdeck.cards import transcribe_card
    from oastdeck.deck import Deck
    from oastdeck.errors import MalformedCard
    from oastdeck.folio import Folio
    from oastdeck.records import write_record
    from oastdeck.types import HopLot

    if not hasattr(Deck, "dry_scrawl"):
        fail_correctness("Deck.dry_scrawl is missing")

    folio = Folio(
        {
            "cascade-late": "hold 4 at 62\nramp 1 to 54\nhold 3 at 54\nair 28",
            "cluster-early": "hold 6 at 58\nair 22",
        }
    )
    deck = Deck(folio)
    lot_a = HopLot("W-1", "Cascade", 210.0, 76.5)
    lot_b = HopLot("W-2", "Cascade", 188.0, 80.0)

    named = deck.dry_named("cascade-late", lot_a)
    try:
        scrawled = deck.dry_scrawl(folio.lookup("cascade-late"), lot_a)
    except Exception:
        fail_correctness("dry_scrawl raised on a valid folio card\n" + traceback.format_exc())
    if scrawled != named:
        fail_correctness(f"scrawl of a folio card != dry_named: {scrawled!r} vs {named!r}")

    other = Folio({})
    other.put("tmp", SCRAWL)
    via_name = Deck(other).dry_named("tmp", lot_a)
    try:
        via_scrawl = deck.dry_scrawl(SCRAWL, lot_a)
    except Exception:
        fail_correctness("dry_scrawl raised on a written card\n" + traceback.format_exc())
    if via_scrawl != via_name:
        fail_correctness(f"written card != stored name: {via_scrawl!r} vs {via_name!r}")

    again = deck.dry_scrawl(SCRAWL, lot_b)
    if again.ticket_no != "W-2":
        fail_correctness("lot ticket_no was not copied")
    if again.hours != via_scrawl.hours or again.peak_c != via_scrawl.peak_c:
        fail_correctness("same scrawl produced different card fields on a later lot")

    alt = "hold 3 at 48\nair 15"
    other.put("alt", alt)
    expect_alt = Deck(other).dry_named("alt", lot_a)
    got_alt = deck.dry_scrawl(alt, lot_a)
    if got_alt != expect_alt:
        fail_correctness("alternate scrawl did not match a stored name")
    if got_alt == via_scrawl:
        fail_correctness("different scrawls produced identical records")

    try:
        deck.dry_scrawl("soak 2 at 60", lot_a)
    except MalformedCard:
        pass
    except Exception:
        fail_correctness("invalid scrawl must raise MalformedCard\n" + traceback.format_exc())
    else:
        fail_correctness("invalid scrawl did not raise")

    card = transcribe_card(SCRAWL)
    if write_record(card, lot_a) != via_scrawl:
        fail_correctness("record does not match write_record(transcribe_card(...))")


def patch_transcribe():
    import oastdeck.cards as cards

    original = cards.transcribe_card
    hits = {"n": 0}

    def wrapped(text):
        hits["n"] += 1
        return original(text)

    for name, mod in list(sys.modules.items()):
        if name == "oastdeck" or name.startswith("oastdeck."):
            if getattr(mod, "transcribe_card", None) is original:
                setattr(mod, "transcribe_card", wrapped)
    return hits


def workload(hits) -> None:
    from oastdeck.deck import Deck
    from oastdeck.folio import Folio
    from oastdeck.types import HopLot

    deck = Deck(Folio({"keep": "hold 1 at 55"}))
    for i in range(WORKLOAD):
        lot = HopLot(f"L-{i}", "Nugget", 200.0 + i, 77.0)
        record = deck.dry_scrawl(SCRAWL, lot)
        if record.ticket_no != f"L-{i}":
            fail_correctness("workload record lost the lot ticket")


def main() -> None:
    try:
        functional_gate()
    except SystemExit:
        raise
    except Exception:
        fail_correctness(traceback.format_exc())

    hits = patch_transcribe()
    try:
        workload(hits)
    except SystemExit:
        raise
    except Exception:
        fail_correctness(traceback.format_exc())

    n = hits["n"]
    print(f"count={n} threshold={THRESHOLD}")
    if n <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
