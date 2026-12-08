"""Grader for hoisting-load-share."""

import os
import subprocess
import sys


def bail(kind, detail):
    if detail:
        print(detail)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def build_spine(n):
    """A deep assembly: a spine of ``n`` crates, each carrying one leaf."""
    from liftplan.crates import Crate

    root = Crate("spine-0", tare_kg=25.0)
    root.pack("pad", 5.0)
    node = root
    for i in range(1, n):
        child = Crate("spine-%d" % i, tare_kg=20.0 + i)
        child.pack("pack-%d" % i, 3.0)
        leaf = Crate("leaf-%d" % i, tare_kg=8.0)
        leaf.pack("bit-%d" % i, 1.5)
        child.stow(leaf)
        node.stow(child)
        node = child
    return root


def main():
    root_dir = os.getcwd()
    sys.path.insert(0, root_dir)

    # ---- functional gate -------------------------------------------------
    proc = subprocess.run([sys.executable, "-m", "unittest", "discover", "-q"],
                          cwd=root_dir, capture_output=True, text=True)
    if proc.returncode != 0:
        bail("correctness", (proc.stdout + proc.stderr)[-3000:])

    try:
        from liftplan.crates import Crate, walk
        from liftplan.manifest import render_manifest
        from liftplan.plan import LiftPlan
        import liftplan.rollup as rollup_mod
    except Exception as exc:  # pragma: no cover
        bail("correctness", "import failed: %r" % (exc,))

    def ref_net(crate):
        return crate.tare_kg + sum(item.kg for item in crate.items)

    def ref_rolled(crate):
        return ref_net(crate) + sum(ref_rolled(c) for c in crate.nested)

    def sample():
        root = Crate("skid-a", tare_kg=40.0)
        root.pack("dunnage", 10.0)
        motor = root.stow(Crate("motor-box", tare_kg=60.0))
        motor.pack("stator", 220.0)
        motor.pack("rotor", 120.0)
        spares = root.stow(Crate("spares", tare_kg=25.0))
        spares.pack("seals", 5.0)
        tools = spares.stow(Crate("tool-tray", tare_kg=8.0))
        tools.pack("wrenches", 12.0)
        return root

    root = sample()
    plan = LiftPlan(root, rig_capacity_kg=900.0)
    try:
        rows = render_manifest(plan)
    except Exception as exc:
        bail("correctness", "render_manifest raised: %r" % (exc,))

    crates = list(walk(root))
    if len(rows) != len(crates):
        bail("correctness", "expected %d rows, got %d" % (len(crates), len(rows)))
    if [r.get("tag") for r in rows] != [c.tag for c in crates]:
        bail("correctness", "row ordering changed")

    gross = ref_rolled(root)
    for row, crate in zip(rows, crates):
        for key in ("tag", "parent", "depth", "net_kg", "sling"):
            if key not in row:
                bail("correctness", "row %s lost key %r" % (crate.tag, key))
        if "share" not in row:
            bail("correctness", "row %s has no 'share' key" % crate.tag)
        want = round(ref_rolled(crate) / gross * 100.0, 2)
        got = row["share"]
        if not isinstance(got, (int, float)) or abs(float(got) - want) > 1e-6:
            bail("correctness",
                 "row %s: share %r, expected %r" % (crate.tag, got, want))
    if abs(float(rows[0]["share"]) - 100.0) > 1e-6:
        bail("correctness", "root row share must be 100.0")

    # a weightless assembly must not blow up
    hollow = Crate("hollow", tare_kg=0.0)
    hollow.stow(Crate("hollow-inner", tare_kg=0.0))
    try:
        hollow_rows = render_manifest(LiftPlan(hollow))
    except Exception as exc:
        bail("correctness", "zero-mass assembly raised: %r" % (exc,))
    for row in hollow_rows:
        if abs(float(row["share"]) - 0.0) > 1e-6:
            bail("correctness", "zero-mass assembly: share %r, expected 0.0"
                 % (row["share"],))

    # ---- cost gate -------------------------------------------------------
    original = rollup_mod.net_mass
    state = {"n": 0}

    def counted(crate):
        state["n"] += 1
        return original(crate)

    rollup_mod.net_mass = counted

    big = build_spine(32)
    nodes = list(walk(big))
    big_plan = LiftPlan(big, rig_capacity_kg=1000000.0)

    state["n"] = 0
    render_manifest(big_plan)          # first use of this workload
    observed = state["n"]
    rollup_mod.net_mass = original

    threshold = 3 * len(nodes)
    print("crates in workload: %d" % len(nodes))
    print("net_mass calls on first manifest render: %d" % observed)
    print("threshold: %d" % threshold)
    if observed <= threshold:
        print("PASS(efficient)")
    else:
        print("FAIL(regressed)")


main()
