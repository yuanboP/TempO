"""Grade shade_ladder: correctness first, then blends on a cold plant."""

import os
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 6


def fail(kind, message):
    print("%s" % message)
    print("FAIL(%s)" % kind)
    raise SystemExit(1)


def build_workload(fixtures):
    """Sixty lots spread over three distinct recipe/vat baths."""
    pairs = [("navy", "JET-1"), ("OLIVE-207", "jet-2"), ("ROSE-063", "WINCH-A")]
    sheet = []
    for index in range(60):
        code, vat_id = pairs[index % 3]
        goods = 20.0 + (index % 12) * 21.5
        sheet.append(
            {
                "lot": "W-%03d" % index,
                "recipe": code,
                "vat": vat_id,
                "goods_kg": goods,
            }
        )
    return sheet


def expected_rows(plant, sheet, tolerance):
    rows = []
    opening = {}
    for entry in sheet:
        recipe = plant.book.normalise(entry["recipe"])
        vat = plant.floor.vat(entry["vat"])
        bath = plant.pool.acquire(recipe, vat)
        depth = round(bath.depth(entry["goods_kg"]), 4)
        key = (recipe.code, vat.vat_id)
        opening.setdefault(key, depth)
        drift = round(depth - opening[key], 4)
        rows.append(
            {
                "lot": entry["lot"],
                "depth": depth,
                "drift": drift,
                "flagged": abs(drift) > tolerance,
            }
        )
    return rows


def pick_tolerance(rows):
    drifts = sorted(abs(row["drift"]) for row in rows)
    spread = [d for d in drifts if d > 0.0]
    if not spread:
        return 0.35
    return (spread[0] + spread[-1]) / 2.0


def main():
    try:
        from dyehouse import UnknownRecipe, UnknownVat, planning
        from dyehouse import liquor as liquor_module
        from tests import fixtures
    except Exception as exc:  # pragma: no cover
        fail("correctness", "package did not import: %r" % (exc,))

    ladder = getattr(planning, "shade_ladder", None)
    if ladder is None or not callable(ladder):
        fail("correctness", "planning.shade_ladder is missing")

    # ---- functional gate -------------------------------------------------
    plant = fixtures.build_plant()
    sheet = build_workload(fixtures)

    probe = fixtures.build_plant()
    baseline = expected_rows(probe, sheet, 0.35)
    tolerance = pick_tolerance(baseline)

    probe = fixtures.build_plant()
    wanted = expected_rows(probe, sheet, tolerance)

    try:
        got = ladder(plant, sheet, tolerance)
    except Exception as exc:
        fail("correctness", "shade_ladder raised on the workload: %r" % (exc,))

    if not isinstance(got, list) or len(got) != len(wanted):
        fail("correctness", "expected %d rows, got %r" % (len(wanted), got))

    for index, (want, have) in enumerate(zip(wanted, got)):
        if not isinstance(have, dict):
            fail("correctness", "row %d is not a dict: %r" % (index, have))
        for field in ("lot", "depth", "drift", "flagged"):
            if field not in have:
                fail("correctness", "row %d is missing %r" % (index, field))
        if have["lot"] != want["lot"]:
            fail("correctness", "row %d lot %r != %r" % (index, have["lot"], want["lot"]))
        for field in ("depth", "drift"):
            try:
                value = float(have[field])
            except (TypeError, ValueError):
                fail("correctness", "row %d %s is not a number: %r" % (index, field, have[field]))
            if abs(value - want[field]) > 1e-9:
                fail(
                    "correctness",
                    "row %d %s %r != %r" % (index, field, have[field], want[field]),
                )
        if bool(have["flagged"]) != bool(want["flagged"]):
            fail(
                "correctness",
                "row %d flagged %r != %r" % (index, have["flagged"], want["flagged"]),
            )

    flags = [row["flagged"] for row in wanted]
    if not (any(flags) and not all(flags)):
        fail("correctness", "grading workload did not produce mixed flags")

    if ladder(fixtures.build_plant(), []) != []:
        fail("correctness", "an empty sheet must return an empty list")

    first_seen = {}
    for row, entry in zip(got, sheet):
        key = (entry["recipe"].strip().upper(), entry["vat"].strip().upper())
        if key not in first_seen:
            first_seen[key] = True
            if abs(float(row["drift"])) > 1e-9:
                fail("correctness", "first lot on a bath must have zero drift")

    grouping = [
        {"lot": "G-1", "recipe": "NAVY-114", "vat": "JET-1", "goods_kg": 90.0},
        {"lot": "G-2", "recipe": "navy", "vat": "jet-1", "goods_kg": 90.0},
    ]
    grouped = ladder(fixtures.build_plant(), grouping)
    if abs(float(grouped[1]["drift"])) > 1e-9:
        fail("correctness", "typed shorthand must group with its filed code")

    bad_recipe = [{"lot": "X", "recipe": "TEAL-999", "vat": "JET-1", "goods_kg": 10.0}]
    try:
        ladder(fixtures.build_plant(), bad_recipe)
    except UnknownRecipe:
        pass
    except Exception as exc:
        fail("correctness", "unknown recipe raised %r" % (exc,))
    else:
        fail("correctness", "unknown recipe did not raise")

    bad_vat = [{"lot": "X", "recipe": "NAVY-114", "vat": "JET-9", "goods_kg": 10.0}]
    try:
        ladder(fixtures.build_plant(), bad_vat)
    except UnknownVat:
        pass
    except Exception as exc:
        fail("correctness", "unknown vat raised %r" % (exc,))
    else:
        fail("correctness", "unknown vat did not raise")

    # ---- cost gate: one cold plant, one call ----------------------------
    calls = {"n": 0}
    original = liquor_module.blend_liquor

    def counted(recipe, vat):
        calls["n"] += 1
        return original(recipe, vat)

    liquor_module.blend_liquor = counted
    try:
        cold = fixtures.build_plant()
        ladder(cold, build_workload(fixtures), tolerance)
    except Exception as exc:
        liquor_module.blend_liquor = original
        fail("correctness", "shade_ladder raised on the cold plant: %r" % (exc,))
    finally:
        liquor_module.blend_liquor = original

    observed = calls["n"]
    print("distinct baths on the sheet: 3")
    print("sheet entries: 60")
    print("blend_liquor calls: %d (threshold: <= %d)" % (observed, THRESHOLD))

    if observed <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
