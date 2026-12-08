"""Oracle for cellar-provenance-cards. Run with python3 from the repo root."""

import subprocess
import sys

RACK_PLAN = [
    ("N1", "north", 14),
    ("N2", "north", 11),
    ("S1", "south", 13),
    ("S2", "south", 10),
    ("W1", "west", 12),
]
VARIETALS = ["cabernet", "merlot", "syrah", "riesling", "gamay", "malbec", "pinot"]

TOTAL_BOTTLES = sum(n for _, _, n in RACK_PLAN)
THRESHOLD = 2 * TOTAL_BOTTLES


def fail(kind, message):
    sys.stdout.write("%s\n" % message)
    sys.stdout.write("FAIL(%s)\n" % kind)
    raise SystemExit(1)


def build_cellar():
    from cellar import Bottle, Cellar, Rack, RackSet

    racks = []
    for rack_index, (rack_id, aisle, count) in enumerate(RACK_PLAN):
        bottles = []
        for position in range(count):
            serial = 1 + rack_index + len(RACK_PLAN) * position
            bottles.append(
                Bottle(
                    "BX-%04d" % serial,
                    1990 + (serial % 30),
                    VARIETALS[serial % len(VARIETALS)],
                    750 if serial % 4 else 1500,
                )
            )
        racks.append(Rack(rack_id, bottles, aisle=aisle))
    racks.append(Rack("Q9", [], aisle="west"))
    return Cellar(RackSet(racks))


KEYS = {
    "code",
    "vintage",
    "varietal",
    "rack_id",
    "aisle",
    "position",
    "card_ref",
    "rack_seal",
}


def gate():
    from cellar.seals import rolling_seal

    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
        capture_output=True,
    )
    if proc.returncode != 0:
        fail("correctness", "existing tests do not pass:\n%s"
             % proc.stderr.decode("utf-8", "replace")[-2000:])

    cellar = build_cellar()
    if not hasattr(cellar, "provenance_cards"):
        fail("correctness", "Cellar.provenance_cards is missing")
    cards = cellar.provenance_cards()

    if not isinstance(cards, list):
        fail("correctness", "provenance_cards must return a list")
    if len(cards) != TOTAL_BOTTLES:
        fail("correctness", "expected %d cards, got %d" % (TOTAL_BOTTLES, len(cards)))

    codes = [c["code"] for c in cards]
    if codes != sorted(codes):
        fail("correctness", "cards are not sorted by bottle code")

    seals = {}
    for rack in cellar.racks.in_order():
        seals[rack.rack_id] = rolling_seal(rack.bottles)

    for card in cards:
        if set(card) != KEYS:
            fail("correctness", "card keys %s != %s" % (sorted(card), sorted(KEYS)))
        rack = cellar.racks.rack(card["rack_id"])
        bottle = rack.bottles[card["position"] - 1]
        if bottle.code != card["code"]:
            fail("correctness", "card %s has wrong position %r"
                 % (card["code"], card["position"]))
        if card["vintage"] != bottle.vintage or card["varietal"] != bottle.varietal:
            fail("correctness", "card %s does not describe its bottle" % card["code"])
        if card["aisle"] != rack.aisle:
            fail("correctness", "card %s has wrong aisle" % card["code"])
        if card["card_ref"] != "%s/%02d" % (rack.rack_id, card["position"]):
            fail("correctness", "card %s has wrong card_ref" % card["code"])
        if card["rack_seal"] != seals[rack.rack_id]:
            fail("correctness", "card %s carries the wrong rack seal" % card["code"])

    if any(c["rack_id"] == "Q9" for c in cards):
        fail("correctness", "an empty rack produced a card")


def measure():
    import cellar.bottles as bottles_mod

    original = bottles_mod.Bottle.seal_token
    tally = {"n": 0}

    def counted(self):
        tally["n"] += 1
        return original(self)

    cellar = build_cellar()
    bottles_mod.Bottle.seal_token = counted
    try:
        cellar.provenance_cards()
    finally:
        bottles_mod.Bottle.seal_token = original
    return tally["n"]


def main():
    sys.path.insert(0, ".")
    gate()
    observed = measure()
    sys.stdout.write("bottle seal tokens computed on first build: %d\n" % observed)
    sys.stdout.write("threshold: %d\n" % THRESHOLD)
    if observed <= THRESHOLD:
        sys.stdout.write("PASS(efficient)\n")
        return 0
    sys.stdout.write("FAIL(regressed)\n")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
