"""Oracle for cellar-drift-audit.

Run with python3 from the repository root after the feature has landed.
"""

import os
import sys
import traceback

sys.path.insert(0, os.getcwd())

THRESHOLD = 4
RACK_SIZE = 40
TOLERANCE = 1.0
SEASONS = 4


def build_lines(count):
    lines = ["# code|cooperage|fill_year|strength|residue|oak|curve"]
    houses = ["Bergeron", "Thoss", "Kaneda", "Vallen"]
    for i in range(count):
        curve = ",".join("%.2f" % (0.40 + ((i * 3 + k) % 11) * 0.15) for k in range(6))
        lines.append("CK-%03d|%s|%d|%.2f|%.2f|%d|%s" % (
            100 + i,
            houses[i % len(houses)],
            1998 + (i % 19),
            58.0 + (i % 17) * 0.35,
            1.5 + (i % 9) * 0.40,
            3 + (i % 7),
            curve,
        ))
    return lines


def expected(records, codes, tolerance, seasons):
    out = []
    for code in codes:
        record = records.get(code)
        if record is None:
            continue
        span = min(seasons, len(record.curve))
        drift = round(
            sum(record.curve[:span]) * (record.oak_index / 10.0)
            - record.residue * (record.strength / 100.0),
            3,
        )
        if drift > tolerance:
            out.append((code, drift))
    out.sort(key=lambda row: (-row[1], row[0]))
    return out


def fail(kind, message):
    sys.stdout.write("%s\n" % message)
    sys.stdout.write("FAIL(%s)\n" % kind)
    sys.exit(1)


def main():
    try:
        import cellarworks
        from cellarworks import CaskRegistry, Rack, RackPlanner, VaultLedger
        import cellarworks.vault as vault_mod
    except Exception:
        traceback.print_exc()
        fail("correctness", "package did not import")

    lines = build_lines(RACK_SIZE + 8)
    codes = ["CK-%03d" % (100 + i) for i in range(RACK_SIZE)]
    codes.append("CK-777")

    # instrumentation from outside the package: wrap the vault sweep in place
    sweeps = {"n": 0}
    original = vault_mod.VaultLedger.read_all

    def counted(self, *args, **kwargs):
        sweeps["n"] += 1
        return original(self, *args, **kwargs)

    vault_mod.VaultLedger.read_all = counted

    try:
        vault = VaultLedger(lines)
        registry = CaskRegistry(vault)
        snapshot = registry.snapshot()
        planner = RackPlanner(registry, snapshot)
        rack = Rack(name="drift", codes=list(codes),
                    tolerance=TOLERANCE, seasons=SEASONS, aisle="C")

        if not hasattr(planner, "drift_audit"):
            fail("correctness", "RackPlanner.drift_audit is missing")

        records = original(vault)
        want = expected(records, codes, TOLERANCE, SEASONS)

        # ---- functional gate first, on a separate planner ----
        gate_planner = RackPlanner(registry, registry.snapshot())
        try:
            got = gate_planner.drift_audit(rack)
        except Exception:
            traceback.print_exc()
            fail("correctness", "drift_audit raised")

        try:
            got = [(str(a), float(b)) for a, b in got]
        except Exception:
            fail("correctness", "drift_audit did not return (code, drift) pairs")

        if len(got) != len(want):
            fail("correctness",
                 "drift_audit returned %d rows, expected %d" % (len(got), len(want)))
        for (gc, gd), (wc, wd) in zip(got, want):
            if gc != wc or abs(gd - wd) > 1e-6:
                fail("correctness",
                     "drift_audit row mismatch: got %r expected %r" % ((gc, gd), (wc, wd)))

        # unknown casks must be skipped, existing behaviour must survive
        empty_rack = Rack(name="empty", codes=["CK-777", "CK-888"],
                          tolerance=TOLERANCE, seasons=SEASONS)
        if gate_planner.drift_audit(empty_rack) != []:
            fail("correctness", "drift_audit did not skip casks the cellar does not hold")
        if len(gate_planner.rotation_order(rack)) != RACK_SIZE:
            fail("correctness", "rotation_order behaviour changed")
        if len(gate_planner.settle_days(rack)) != RACK_SIZE:
            fail("correctness", "settle_days behaviour changed")

        # ---- cost gate: first use of the workload on a fresh planner ----
        fresh = RackPlanner(registry, registry.snapshot())
        sweeps["n"] = 0
        fresh.drift_audit(rack)
        observed = sweeps["n"]
    finally:
        vault_mod.VaultLedger.read_all = original

    sys.stdout.write("rack casks: %d\n" % len(codes))
    sys.stdout.write("shelf sweeps observed: %d\n" % observed)
    sys.stdout.write("threshold: <= %d\n" % THRESHOLD)

    if observed <= THRESHOLD:
        sys.stdout.write("PASS(efficient)\n")
        sys.exit(0)
    sys.stdout.write("FAIL(regressed)\n")
    sys.exit(1)


main()
