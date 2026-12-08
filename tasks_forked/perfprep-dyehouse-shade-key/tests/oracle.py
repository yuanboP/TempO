"""Grading harness: correctness gate first, then curve-expansion accounting."""

import sys

THRESHOLD = 12


def fail(kind, message):
    print("observed: n/a  threshold: <= {}".format(THRESHOLD))
    print(message)
    print("FAIL({})".format(kind))
    sys.exit(1)


def main():
    sys.path.insert(0, ".")
    try:
        import dyehouse
        import dyehouse.calibration as calibration
        import dyehouse.inspection  # noqa: F401
        import dyehouse.loading  # noqa: F401
        import dyehouse.planning as planning
        import dyehouse.reporting  # noqa: F401
        import dyehouse.workload as workload
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "import failed: {!r}".format(exc))

    catalog = workload.weekly_catalog()

    # ---- functional gate -------------------------------------------------
    try:
        sample = workload.weekly_lots(9)
        records = planning.plan_run(catalog, sample)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "plan_run raised: {!r}".format(exc))

    if len(records) != len(sample):
        fail("correctness", "plan_run returned {} records for {} lots".format(len(records), len(sample)))

    for lot, record in zip(sample, records):
        if "shade_key" not in record:
            fail("correctness", "record for {} has no shade_key".format(lot.lot_id))
        expected = calibration.shade_key(
            calibration.retint(
                calibration.build_bundle(catalog.recipe(lot.recipe_id)),
                lot.tint_offset,
            )
        )
        if record["shade_key"] != expected:
            fail(
                "correctness",
                "shade_key for {}: got {!r} want {!r}".format(lot.lot_id, record["shade_key"], expected),
            )
        if record["lot_id"] != lot.lot_id or record["recipe_id"] != lot.recipe_id:
            fail("correctness", "record identity drifted for {}".format(lot.lot_id))
        clock = 0
        for stage in record["stages"]:
            if stage["starts_at"] != clock:
                fail("correctness", "stage clock broke for {}".format(lot.lot_id))
            clock += stage["minutes"]
        if clock != record["total_minutes"]:
            fail("correctness", "total_minutes wrong for {}".format(lot.lot_id))
        for charge in record["charges"]:
            if charge["litres"] > 420.0 + 1e-9:
                fail("correctness", "vessel overfilled for {}".format(lot.lot_id))

    keys = {r["shade_key"] for r in records}
    if len(keys) < 2:
        fail("correctness", "shade_key is not lot-sensitive")

    # ---- accounting ------------------------------------------------------
    original = calibration.build_bundle
    counter = {"n": 0}

    def counted(recipe):
        counter["n"] += 1
        return original(recipe)

    patched = 0
    for name, module in list(sys.modules.items()):
        if not (name == "dyehouse" or name.startswith("dyehouse.")):
            continue
        if getattr(module, "build_bundle", None) is original:
            setattr(module, "build_bundle", counted)
            patched += 1
    if patched == 0:
        fail("correctness", "could not instrument build_bundle")

    lots = workload.weekly_lots(48)
    try:
        planning.plan_run(catalog, lots)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "full run raised: {!r}".format(exc))

    observed = counter["n"]
    print("observed: {}  threshold: <= {}".format(observed, THRESHOLD))
    print("PASS(efficient)" if observed <= THRESHOLD else "FAIL(regressed)")
    sys.exit(0 if observed <= THRESHOLD else 1)


main()
