"""Grade a dyehouse patch: correctness first, then firebox count."""
import sys
import traceback
import unittest


def emit_correctness():
    print("FAIL(correctness)")
    sys.exit(0)


def functional_gate():
    loader = unittest.defaultTestLoader
    suite = loader.discover(".", pattern="test_*.py")
    result = unittest.TextTestRunner(stream=sys.stderr, verbosity=0).run(suite)
    if not result.wasSuccessful():
        raise RuntimeError("existing tests failed")

    from dyehouse.api import sample_swatch
    from dyehouse.cloth import RibbonLot
    from dyehouse.recipes import INDIGO, MADDER, WELD
    from dyehouse.vats import tint_ribbon

    lot = tint_ribbon(INDIGO, "silk", 12.0)
    if not isinstance(lot, RibbonLot):
        raise RuntimeError("tint_ribbon must return a RibbonLot")
    if lot.fibre != "silk" or lot.metres != 12.0:
        raise RuntimeError("lot fields do not match the arguments")
    card = sample_swatch(INDIGO, "silk")
    if lot.shade != card.shade:
        raise RuntimeError("shade does not match sample_swatch")
    if lot.liquor_key != INDIGO.key():
        raise RuntimeError("liquor_key does not match the liquor")

    other = tint_ribbon(MADDER, "wool", 4)
    if other.shade != sample_swatch(MADDER, "wool").shade:
        raise RuntimeError("madder shade mismatch")
    if other.shade == lot.shade:
        raise RuntimeError("different liquors must not share a shade")

    again = tint_ribbon(INDIGO, "silk", 3.5)
    if again.shade != lot.shade or again.metres != 3.5:
        raise RuntimeError("a second lot from the same liquor is wrong")

    weld = tint_ribbon(WELD, "linen", 1)
    if weld.shade != sample_swatch(WELD, "linen").shade:
        raise RuntimeError("weld shade mismatch")

    for bad in (0, -1, 0.0):
        try:
            tint_ribbon(INDIGO, "cotton", bad)
        except ValueError:
            continue
        raise RuntimeError("expected ValueError for metres=%r" % (bad,))


def measure():
    import dyehouse.recipes as recipes
    import dyehouse.vats as vats

    original = vats.Vat.__init__
    seen = {"n": 0}

    def wrapped(self, liquor):
        seen["n"] += 1
        return original(self, liquor)

    vats.Vat.__init__ = wrapped

    liquor = recipes.Liquor("cutch", "alum", 16, 85)
    from dyehouse.vats import tint_ribbon

    last = None
    for step in range(12):
        last = tint_ribbon(liquor, "cotton", 2.0 + step)
        if last.fibre != "cotton" or last.metres != 2.0 + step:
            raise RuntimeError("workload lot is malformed")
        if last.liquor_key != liquor.key():
            raise RuntimeError("workload liquor_key is wrong")
    if last is None:
        raise RuntimeError("workload produced nothing")
    return seen["n"]


def main():
    try:
        functional_gate()
    except Exception:
        traceback.print_exc(file=sys.stderr)
        emit_correctness()

    try:
        observed = measure()
    except Exception:
        traceback.print_exc(file=sys.stderr)
        emit_correctness()

    threshold = 3
    print("observed=%s threshold=%s" % (observed, threshold))
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
