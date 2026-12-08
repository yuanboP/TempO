"""Grading script: run from the repository root with python3."""

import subprocess
import sys


def build_rig(levels, fan, lamps_per_leaf, prefix="c"):
    from rigging.truss import Cluster, Fixture

    models = ["par-64", "wash-575", "beam-230", "strip-12"]
    accessories = [(), ("gel-frame",), ("top-hat", "safety-cable"), ("iris",)]
    counter = [0]

    def make(level, name):
        if level == levels:
            kids = []
            for i in range(lamps_per_leaf):
                counter[0] += 1
                kids.append(
                    Fixture(
                        "L%d" % counter[0],
                        models[counter[0] % len(models)],
                        accessories[counter[0] % len(accessories)],
                        clamps=1 + (counter[0] % 2),
                    )
                )
            return Cluster(name, 500.0, kids)
        return Cluster(
            name,
            5000.0,
            [make(level + 1, "%s.%d" % (name, i)) for i in range(fan)],
        )

    return make(0, prefix)


def count_lamps(root):
    from rigging.truss import fixtures

    return sum(1 for _ in fixtures(root))


def reference_lines(node, depth=0):
    """What the tags must say, worked out without touching the package printer."""
    from rigging import catalog
    from rigging.truss import Fixture

    indent = "  " * depth

    def carried(item):
        if isinstance(item, Fixture):
            return catalog.rated_load(item)
        return round(sum(carried(child) for child in item.children), 3)

    if isinstance(node, Fixture):
        return ["%s- %s [%s]" % (indent, node.tag, node.model)]
    out = [
        "%s%s :: hoist %g kg :: carrying %.1f kg"
        % (indent, node.name, node.hoist, carried(node))
    ]
    for child in node.children:
        out.extend(reference_lines(child, depth + 1))
    return out


def fail(reason, detail):
    print("%s: %s" % (reason, detail))
    print("FAIL(correctness)")
    sys.exit(1)


def main():
    # ---- functional gate -------------------------------------------------
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-q"],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        fail("package tests", (proc.stdout + proc.stderr)[-1500:].strip())

    from rigging.labels import render_labels
    from rigging.truss import Cluster, Fixture

    checks = [
        Cluster(
            "upstage",
            90.0,
            [
                Fixture("u1", "par-64", ["gel-frame"]),
                Fixture("u2", "par-64", ["gel-frame"]),
            ],
        ),
        Cluster(
            "house",
            400.0,
            [
                Cluster(
                    "downstage",
                    180.0,
                    [
                        Fixture("d1", "spot-1200", ["gobo-wheel", "iris"]),
                        Fixture("d2", "wash-575", ["barndoor"], clamps=2),
                    ],
                ),
                Cluster(
                    "sides",
                    120.0,
                    [
                        Cluster("boom-sl", 40.0, [Fixture("s1", "profile-750")]),
                        Cluster(
                            "boom-sr",
                            40.0,
                            [
                                Fixture("s2", "profile-750", ["colour-scroller"]),
                                Fixture("s3", "blinder-4"),
                            ],
                        ),
                    ],
                ),
                Fixture("h1", "haze-mini"),
            ],
        ),
        build_rig(2, 2, 2, prefix="grid"),
    ]

    for rig in checks:
        want = reference_lines(rig)
        try:
            got = render_labels(rig)
        except Exception as exc:  # noqa: BLE001
            fail("render_labels raised", "%s: %s" % (type(exc).__name__, exc))
        if list(got) != want:
            for i, (a, b) in enumerate(zip(list(got) + [None] * len(want), want)):
                if a != b:
                    fail("label line %d" % i, "got %r want %r" % (a, b))
            fail("label count", "got %d lines want %d" % (len(got), len(want)))

    # ---- cost gate -------------------------------------------------------
    from rigging import catalog

    class CountingRatings(dict):
        hits = 0

        def __getitem__(self, key):
            CountingRatings.hits += 1
            return dict.__getitem__(self, key)

    original_rated = catalog.rated_load
    wrapped = {"n": 0}

    def counting_rated_load(fixture):
        wrapped["n"] += 1
        return original_rated(fixture)

    catalog.BODIES = CountingRatings(catalog.BODIES)
    catalog.rated_load = counting_rated_load

    workload = build_rig(6, 2, 4, prefix="tour")
    lamps = count_lamps(workload)
    threshold = lamps * 2

    CountingRatings.hits = 0
    wrapped["n"] = 0
    render_labels(workload)
    observed = max(CountingRatings.hits, wrapped["n"])

    catalog.BODIES = dict(catalog.BODIES)
    catalog.rated_load = original_rated

    print("lamps in workload: %d" % lamps)
    print("fixture ratings taken: %d" % observed)
    print("threshold: %d" % threshold)
    if observed <= threshold:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
