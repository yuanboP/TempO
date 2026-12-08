"""Oracle for quarto-provenance-stamps.

Run from the repository root:  python3 oracle.py
"""

import sys

sys.path.insert(0, ".")

GATHERINGS = 7
PER_GATHERING = 9
THRESHOLD = 14  # twice the number of gatherings in the workload


def build_workload(model):
    gatherings = []
    for index in range(GATHERINGS):
        gathering_id = "g%02d" % index
        leaves = tuple(
            model.Leaf(
                leaf_id="%s-l%02d" % (gathering_id, position),
                gathering_id=gathering_id,
                position=position,
                impression=("%s::%d::impression" % (gathering_id, position)).encode(
                    "utf-8"
                ),
            )
            for position in range(PER_GATHERING)
        )
        gatherings.append(
            model.Gathering(gathering_id=gathering_id, leaves=leaves)
        )
    return model.Volume(title="workload", gatherings=tuple(gatherings))


def fail(kind, message):
    print("observed=- threshold=%d" % THRESHOLD)
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    try:
        from quarto import model, seal as seal_mod, stamps
    except Exception as exc:  # pragma: no cover - import failure
        fail("correctness", "import failed: %r" % (exc,))

    provenance_stamps = getattr(stamps, "provenance_stamps", None)
    if provenance_stamps is None:
        fail("correctness", "quarto.stamps.provenance_stamps is missing")

    volume = build_workload(model)

    # Expected answer, worked out here rather than through the package's own
    # stamping path.
    expected = []
    for gathering in sorted(volume.gatherings, key=lambda g: g.gathering_id):
        gathering_seal = seal_mod.fold_seal(gathering)
        for leaf in gathering.in_fold_order():
            expected.append(
                (
                    leaf.leaf_id,
                    leaf.gathering_id,
                    gathering_seal,
                    stamps.mark_for(leaf, gathering_seal),
                )
            )

    counter = {"n": 0}

    real_impressions = model.Gathering.impressions
    real_fold_seal = seal_mod.fold_seal
    walks = {"impressions": 0, "fold_seal": 0}

    def counted_impressions(self, *a, **k):
        walks["impressions"] += 1
        return real_impressions(self, *a, **k)

    def counted_fold_seal(*a, **k):
        walks["fold_seal"] += 1
        return real_fold_seal(*a, **k)

    model.Gathering.impressions = counted_impressions
    seal_mod.fold_seal = counted_fold_seal
    try:
        produced = provenance_stamps(volume)
    except Exception as exc:
        model.Gathering.impressions = real_impressions
        seal_mod.fold_seal = real_fold_seal
        fail("correctness", "provenance_stamps raised: %r" % (exc,))
    finally:
        model.Gathering.impressions = real_impressions
        seal_mod.fold_seal = real_fold_seal

    counter["n"] = max(walks["impressions"], walks["fold_seal"])

    # ---- functional gate -------------------------------------------------
    try:
        actual = [
            (s.leaf_id, s.gathering_id, s.seal, s.mark) for s in list(produced)
        ]
    except Exception as exc:
        fail("correctness", "result is not a sequence of stamps: %r" % (exc,))

    if len(actual) != len(expected):
        fail(
            "correctness",
            "expected %d stamps, got %d" % (len(expected), len(actual)),
        )
    for got, want in zip(actual, expected):
        if got != want:
            fail("correctness", "stamp mismatch: got %r want %r" % (got, want))

    # ---- cost gate -------------------------------------------------------
    observed = counter["n"]
    print("observed=%d threshold=%d" % (observed, THRESHOLD))
    if observed <= THRESHOLD:
        print("PASS(efficient)")
        sys.exit(0)
    print("FAIL(regressed)")
    sys.exit(1)


if __name__ == "__main__":
    main()
