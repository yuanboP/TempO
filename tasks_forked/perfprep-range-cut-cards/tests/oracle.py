import os
import sys
import traceback
import unittest

ROOT = os.path.abspath(os.getcwd())
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

THRESHOLD = 3


def _fail_correctness(detail=None):
    if detail:
        print(detail)
    print("FAIL(correctness)")
    raise SystemExit(0)


def _specs(n):
    from rangebook.marks import BrandSpec, EarMark

    specs = []
    positions = ("LH", "RH", "LS", "RS", "LR", "RR")
    styles = ("crop", "split", "underbit", "overbit", "swallowfork")
    for i in range(n):
        code = "M%02d" % i
        specs.append(
            BrandSpec(
                code,
                "iron-%d" % i,
                positions[i % len(positions)],
                (EarMark("L" if i % 2 == 0 else "R", styles[i % len(styles)]),),
                "Owner%d" % i,
                "Ranch%d" % i,
            )
        )
    return specs


def _expect_card(spec):
    return {
        "code": spec.code,
        "present": True,
        "iron": spec.iron,
        "position": spec.position,
        "earmarks": [{"ear": m.ear, "style": m.style} for m in spec.earmarks],
        "owner": spec.owner,
        "ranch": spec.ranch,
    }


def run_existing_tests():
    loader = unittest.TestLoader()
    suite = loader.discover("tests")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    if not result.wasSuccessful():
        _fail_correctness("existing tests failed")


def run_feature_gate():
    try:
        from rangebook.book import seal_of
        from rangebook.build import make_book
        from rangebook.cards import absent_card, card_for, cut_cards
        from rangebook.clerk import brand_in_book
        from rangebook.marks import BrandSpec, EarMark
    except Exception:
        traceback.print_exc()
        _fail_correctness("import failed")

    specs = _specs(8)
    extra = BrandSpec("Z9", "zed", "LH", (EarMark("L", "crop"),), "Zed", "Zed Ranch")
    book = make_book("Willow", specs)

    try:
        empty = cut_cards(book, [])
        if empty != []:
            _fail_correctness("empty request")

        codes = ["M00", "M03", "GONE", "M00", "M07"]
        cards = cut_cards(book, codes)
        if len(cards) != 5:
            _fail_correctness("length")
        if [c["code"] for c in cards] != codes:
            _fail_correctness("order")
        if cards[0] != _expect_card(specs[0]):
            _fail_correctness("first present")
        if cards[1] != _expect_card(specs[3]):
            _fail_correctness("middle present")
        if cards[2] != absent_card("GONE"):
            _fail_correctness("absent")
        if cards[3] != cards[0]:
            _fail_correctness("duplicate")
        if cards[4] != _expect_card(specs[7]):
            _fail_correctness("last present")

        # Isolated book; prior seal must not leak into another book.
        other = make_book("Cedar", [extra])
        other_cards = cut_cards(other, ["Z9", "M00"])
        if other_cards[0] != _expect_card(extra):
            _fail_correctness("other present")
        if other_cards[1] != absent_card("M00"):
            _fail_correctness("other absent")

        # Already-bound book still answers.
        bound = make_book("Pine", specs)
        seal_of(bound)
        bound_cards = cut_cards(bound, ["M02", "MISS"])
        if bound_cards[0] != _expect_card(specs[2]):
            _fail_correctness("bound present")
        if bound_cards[1] != absent_card("MISS"):
            _fail_correctness("bound absent")

        # card_for helpers remain.
        if card_for(None, "X") != absent_card("X"):
            _fail_correctness("card_for helper")

        rec = brand_in_book(book, "M01")
        if card_for(rec, "M01") != _expect_card(specs[1]):
            _fail_correctness("matches clerk record")

        # Must not mutate the request sequence.
        req = ["M04", "M05"]
        snapshot = list(req)
        cut_cards(book, req)
        if req != snapshot:
            _fail_correctness("mutated request")
    except SystemExit:
        raise
    except Exception:
        traceback.print_exc()
        _fail_correctness("feature raised")


def measure():
    import rangebook.compile as compile_mod

    orig = compile_mod.compile_roll
    box = {"n": 0}

    def wrapped(*args, **kwargs):
        box["n"] += 1
        return orig(*args, **kwargs)

    for module in list(sys.modules.values()):
        try:
            if getattr(module, "compile_roll", None) is orig:
                setattr(module, "compile_roll", wrapped)
        except Exception:
            pass

    from rangebook.build import make_book
    from rangebook.cards import cut_cards

    specs = _specs(24)
    book = make_book("Willow", specs)
    codes = [
        "M00",
        "M03",
        "GONE",
        "M07",
        "M00",
        "M11",
        "M15",
        "MISS",
        "M19",
        "M02",
        "M22",
        "M08",
        "M13",
        "M04",
        "NOPE",
        "M17",
    ]
    cards = cut_cards(book, codes)
    if len(cards) != len(codes):
        _fail_correctness("measure length")
    if cards[0]["present"] is not True or cards[2]["present"] is not False:
        _fail_correctness("measure cards")
    return box["n"]


def main():
    run_existing_tests()
    run_feature_gate()
    count = measure()
    print("count=%d threshold=%d" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
