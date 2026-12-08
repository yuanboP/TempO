"""Oracle for kilnworks-inversion-report."""

import importlib
import sys

sys.path.insert(0, ".")

THRESHOLD = 2

SHELVES = 4
THRESHOLDS = [573, 700, 850, 980, 1050, 1400]


def build_wares(ware_module):
    load = []
    for shelf in range(1, SHELVES + 1):
        for slot in range(6):
            load.append(
                ware_module.Ware(
                    "w-%d-%02d" % (shelf, slot),
                    shelf,
                    THRESHOLDS[slot],
                )
            )
    load.reverse()
    return load


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    raise SystemExit(0)


def main():
    try:
        from kilnworks import firing as firing_mod
        from kilnworks import curves, query, recipes
        from kilnworks import wares as ware_mod
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "import failed: %r" % (exc,))

    recipe = recipes.glaze_recipe()
    load = build_wares(ware_mod)

    # ---- functional gate -------------------------------------------------
    try:
        run = firing_mod.Firing(recipe, ref="G-77", shelves=SHELVES)
        got = list(run.inversion_report(load))
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "inversion_report raised: %r" % (exc,))

    want = sorted(
        (
            (ware.ref, ware.shelf, query.crossing_minute(recipe, ware.inversion_c))
            for ware in load
        ),
        key=lambda row: (row[1], row[0]),
    )

    if len(got) != len(want):
        fail("correctness", "expected %d entries, got %d" % (len(want), len(got)))

    for entry, row in zip(got, want):
        try:
            actual = (entry.ref, entry.shelf, entry.minute)
        except AttributeError as exc:
            fail("correctness", "entry missing field: %r" % (exc,))
        if actual != row:
            fail("correctness", "expected %r, got %r" % (row, actual))

    if any(row[2] is None for row in want) is False:
        fail("correctness", "oracle workload lost its unreachable threshold")

    try:
        if list(run.inversion_report([])) != []:
            fail("correctness", "empty load should give an empty report")
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "empty load raised: %r" % (exc,))

    cold = firing_mod.Firing(recipes.lustre_recipe(), ref="L-9", shelves=1)
    only = [ware_mod.Ware("w-1-00", 1, 1400)]
    try:
        entry = list(cold.inversion_report(only))[0]
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "unreached threshold raised: %r" % (exc,))
    if entry.minute is not None:
        fail("correctness", "unreached threshold should give minute=None")

    # ---- cost gate -------------------------------------------------------
    state = {"count": 0, "armed": False}
    original = curves.expand_curve

    def counting_expand_curve(*args, **kwargs):
        if state["armed"]:
            state["count"] += 1
        return original(*args, **kwargs)

    curves.expand_curve = counting_expand_curve
    try:
        importlib.reload(query)
        importlib.reload(firing_mod)

        fresh_load = build_wares(ware_mod)
        fresh_run = firing_mod.Firing(recipe, ref="G-78", shelves=SHELVES)

        state["armed"] = True
        fresh_run.inversion_report(fresh_load)
        state["armed"] = False
    finally:
        curves.expand_curve = original

    count = state["count"]
    print("wares in load: %d" % len(load))
    print("expand_curve calls during first inversion_report: %d" % count)
    print("threshold: %d" % THRESHOLD)
    if count <= THRESHOLD:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
