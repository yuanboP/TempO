"""Grade a yard-sweep implementation: correctness first, then registry traffic."""

import sys

THRESHOLD = 2
SWEEP_SIZE = 40


def fail(kind, why):
    print("reason: " + why)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        import apiary.transport as transport
        from apiary.findings import sweep_row
        from apiary.hives import Hive, Observation
        from apiary.lodging import lodge_yard_sweep
        from apiary.transport import Courier, seal_row
        from apiary.yard import Yard
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "import failed: %r" % (exc,))

    # ---- functional gate -------------------------------------------------
    yard = Yard(
        "Coppice Bank",
        [Hive("H-04", 4), Hive("H-01", 1, queen_marked=True), Hive("H-03", 3), Hive("H-02", 2)],
    )
    seen = {
        "H-01": [Observation("brood", 4), Observation("stores", 3)],
        "H-03": [Observation("pest", 1, "mites")],
    }
    courier = Courier()
    try:
        receipt = lodge_yard_sweep(courier, yard, seen, swept_on="2024-06-02")
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "lodge_yard_sweep raised %r" % (exc,))

    if getattr(receipt, "yard", None) != "Coppice Bank":
        fail("correctness", "receipt.yard was %r" % (getattr(receipt, "yard", None),))
    if getattr(receipt, "swept_on", None) != "2024-06-02":
        fail("correctness", "receipt.swept_on was %r" % (getattr(receipt, "swept_on", None),))

    stamps = dict(getattr(receipt, "stamps", {}) or {})
    if sorted(stamps) != ["H-01", "H-02", "H-03", "H-04"]:
        fail("correctness", "every hive in the yard should be stamped, got %r" % (sorted(stamps),))
    if list(getattr(receipt, "order", []) or []) != ["H-01", "H-02", "H-03", "H-04"]:
        fail("correctness", "receipt.order was %r" % (list(getattr(receipt, "order", []) or []),))

    for hive in yard.hives_in_slot_order():
        want = seal_row(sweep_row(hive, seen.get(hive.tag, []), "2024-06-02"))
        if stamps.get(hive.tag) != want:
            fail(
                "correctness",
                "stamp for %s was %r, registry answers %r"
                % (hive.tag, stamps.get(hive.tag), want),
            )

    if courier.rows_lodged() != 4:
        fail("correctness", "%d rows reached the registry, expected 4" % courier.rows_lodged())

    empty = Courier()
    try:
        blank = lodge_yard_sweep(empty, Yard("Fallow", []), {}, swept_on="2024-06-02")
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "empty yard raised %r" % (exc,))
    if dict(getattr(blank, "stamps", {}) or {}):
        fail("correctness", "an empty yard should stamp nothing")
    if empty.rows_lodged() != 0:
        fail("correctness", "an empty yard lodged %d rows" % empty.rows_lodged())

    # ---- traffic on the first sweep of a full yard -----------------------
    calls = {"n": 0}
    original = transport.post_manifest

    def counted(endpoint, rows):
        calls["n"] += 1
        return original(endpoint, rows)

    transport.post_manifest = counted
    try:
        big = Yard(
            "Long Meadow",
            [Hive("H-%02d" % i, i, queen_marked=(i % 3 == 0)) for i in range(1, SWEEP_SIZE + 1)],
        )
        noted = {
            "H-%02d" % i: [Observation("brood", (i % 4) + 1)]
            for i in range(1, SWEEP_SIZE + 1, 2)
        }
        out = lodge_yard_sweep(Courier(), big, noted, swept_on="2024-06-09")
    except Exception as exc:  # noqa: BLE001
        transport.post_manifest = original
        fail("correctness", "full yard sweep raised %r" % (exc,))
    finally:
        transport.post_manifest = original

    if len(dict(getattr(out, "stamps", {}) or {})) != SWEEP_SIZE:
        fail("correctness", "full yard produced %d stamps" % len(getattr(out, "stamps", {}) or {}))

    print("hives swept: %d" % SWEEP_SIZE)
    print("manifests posted: %d" % calls["n"])
    print("threshold: %d" % THRESHOLD)
    if calls["n"] <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
