import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

THRESHOLD = 4
REPEATS = 20
SKETCH = "LUFF 11.0\nLEECH 10.2\nFOOT 4.4\nGORES 3\n"
OTHER = "LUFF 14.5\nLEECH 15.8\nFOOT 8.0\nGORES 5\n"


def fail_correctness(detail=""):
    if detail:
        print(detail)
    print("FAIL(correctness)")
    raise SystemExit(0)


def functional_gate():
    probe = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q"],
        cwd=str(Path.cwd()),
        capture_output=True,
        text=True,
    )
    if probe.returncode != 0:
        fail_correctness(probe.stdout + probe.stderr)

    try:
        from sail_loft.catalog import STOCK, stock_chest
        from sail_loft.errors import SketchError
        from sail_loft.jobs import hoist_named, hoist_sketch
        from sail_loft.loft import Loft
        from sail_loft.rules import CutRules
        from sail_loft.wind import Wind
    except Exception as exc:
        fail_correctness(repr(exc))

    loft = Loft(stock_chest(), CutRules())
    wind = Wind(14, "beam")
    try:
        got = hoist_sketch(loft, STOCK["jib"], wind)
        named = hoist_named(loft, "jib", wind)
    except Exception as exc:
        fail_correctness(repr(exc))

    if not isinstance(got, dict) or set(got) != {"drive", "heel", "area", "reefed"}:
        fail_correctness("bad keys")
    if got != named:
        fail_correctness("sketch of a named plan must match hoist_named")
    if got.get("reefed") is not False:
        fail_correctness("full hoist must not be reefed")

    again = hoist_sketch(loft, STOCK["jib"], wind)
    if again != got:
        fail_correctness("repeat hoist must match")

    other = hoist_sketch(loft, OTHER, wind)
    if other["area"] == got["area"]:
        fail_correctness("different sketches must differ in area")

    try:
        hoist_sketch(loft, "not a sail", wind)
    except SketchError:
        pass
    else:
        fail_correctness("expected SketchError")


def measure():
    import sail_loft.cutter as cutter
    from sail_loft.catalog import stock_chest
    from sail_loft.jobs import hoist_sketch
    from sail_loft.loft import Loft
    from sail_loft.rules import CutRules
    from sail_loft.wind import Wind

    real = cutter.cut_panels
    box = {"n": 0}

    def wrapped(source, rules):
        box["n"] += 1
        return real(source, rules)

    cutter.cut_panels = wrapped
    try:
        loft = Loft(stock_chest(), CutRules())
        wind = Wind(12, "beam")
        for _ in range(REPEATS):
            hoist_sketch(loft, SKETCH, wind)
    except Exception as exc:
        fail_correctness(repr(exc))
    finally:
        cutter.cut_panels = real
    return box["n"]


def main():
    functional_gate()
    count = measure()
    print(f"count={count} threshold={THRESHOLD}")
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


if __name__ == "__main__":
    main()
