#!/usr/bin/env python3
"""Oracle for dyehouse-swatch-card.

Run from the repository root:  python3 oracle.py
"""
import sys
import traceback

sys.path.insert(0, ".")

THRESHOLD = 6


def build_card():
    from dyehouse import Recipe, Swatch

    recipes = [
        Recipe("madder", ("madder-root", "weld")),
        Recipe("woad", ("woad-leaf", "bran")),
        Recipe("cochineal", ("cochineal", "cream-of-tartar", "weld")),
    ]
    depths = [0.25, 0.5, 1.0, 1.5, 2.0, 3.0]
    card = []
    for step, depth in enumerate(depths):
        for recipe in recipes:
            card.append(Swatch("%s-%d" % (recipe.name, step), recipe, depth))
    return card


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        import dyehouse
        import dyehouse.bath
        import dyehouse.vat
        from dyehouse import Vat
        from dyehouse.report import RunReport
        import dyehouse.runs as runs
    except Exception:
        traceback.print_exc()
        fail("correctness", "package did not import")

    if not hasattr(runs, "run_swatch_card"):
        fail("correctness", "dyehouse.runs.run_swatch_card is missing")

    card = build_card()

    # ---- functional gate -------------------------------------------------
    reference_vat = Vat(liquor_ratio=20.0)
    expected = [reference_vat.dye(swatch) for swatch in card]
    expected_recipes = tuple(sorted({e.recipe_name for e in expected}))

    try:
        report = runs.run_swatch_card(card)
    except Exception:
        traceback.print_exc()
        fail("correctness", "run_swatch_card raised on a plain list")

    if not isinstance(report, RunReport):
        fail("correctness", "expected a RunReport, got %r" % type(report))
    if list(report.entries) != expected:
        fail("correctness", "entries do not match the per-swatch results in card order")
    if tuple(report.recipes) != expected_recipes:
        fail("correctness", "recipes should be %r, got %r" % (expected_recipes, tuple(report.recipes)))

    try:
        from_generator = runs.run_swatch_card(swatch for swatch in card)
    except Exception:
        traceback.print_exc()
        fail("correctness", "run_swatch_card raised on a generator")
    if list(from_generator.entries) != expected:
        fail("correctness", "generator input gave different entries")

    try:
        empty = runs.run_swatch_card([])
    except Exception:
        traceback.print_exc()
        fail("correctness", "run_swatch_card raised on an empty card")
    if len(empty.entries) != 0 or len(empty.recipes) != 0:
        fail("correctness", "an empty card should give an empty report")

    ratio_vat = Vat(liquor_ratio=7.5)
    expected_ratio = [ratio_vat.dye(swatch) for swatch in card]
    try:
        at_ratio = runs.run_swatch_card(card, liquor_ratio=7.5)
    except Exception:
        traceback.print_exc()
        fail("correctness", "run_swatch_card raised with liquor_ratio=7.5")
    if list(at_ratio.entries) != expected_ratio:
        fail("correctness", "liquor_ratio was not honoured")

    # ---- cost gate -------------------------------------------------------
    # Instrumented from outside the package: wrap prepare_bath everywhere it
    # is bound, then run one fresh card and count.
    counter = {"n": 0}
    originals = {}
    for module in (dyehouse.bath, dyehouse.vat, dyehouse, runs):
        target = getattr(module, "prepare_bath", None)
        if target is None:
            continue
        originals[module] = target

    base = dyehouse.bath.prepare_bath

    def counting(*args, **kwargs):
        counter["n"] += 1
        return base(*args, **kwargs)

    for module in originals:
        setattr(module, "prepare_bath", counting)
    try:
        fresh_card = build_card()
        runs.run_swatch_card(fresh_card)
    finally:
        for module, target in originals.items():
            setattr(module, "prepare_bath", target)

    observed = counter["n"]
    print("bath preparations on a %d-row card (3 recipes): %d" % (len(card), observed))
    print("threshold: <= %d" % THRESHOLD)

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


main()
