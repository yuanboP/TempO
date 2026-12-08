"""Grade an implementation of glasshouse.preview.trace.

Run from the repository root:  python3 oracle.py
"""

import importlib
import pkgutil
import sys

THRESHOLD = 12

BAYS = ["bay.1", "bay.2", "bay.3", "bay.4", "BAY.5", " bay.6 ", "bay.11", "shed.1"]
MOODS = [
    ("warm",),
    ("Hot",),
    ("dry",),
    ("bright",),
    ("cold",),
    ("still",),
    ("warm", "vented"),
    ("cold", "heating"),
    ("bright", "dry"),
    (),
    ("sensor.fault",),
    ("wet", "shaded"),
]


def build_readings(Reading):
    rows = []
    n = 0
    for bay in BAYS:
        for mood in MOODS:
            n += 1
            rows.append(Reading("r%03d" % n, bay.strip(), (bay,) + mood, 20.0 + n % 9, 40.0))
    return rows


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def main():
    sys.path.insert(0, ".")
    import glasshouse
    from glasshouse import selectors as selectors_mod
    from glasshouse.dispatch import dispatch
    from glasshouse.presets import house_book
    from glasshouse.readings import Reading
    from glasshouse import preview as preview_mod

    trace = getattr(preview_mod, "trace", None)
    if not callable(trace):
        fail("correctness", "glasshouse.preview.trace is missing or not callable")

    readings = build_readings(Reading)

    # ---- functional gate -------------------------------------------------
    gate_book = house_book()
    expected = [
        {
            "reading": reading.id,
            "rules": [action.rule_id for action in dispatch(gate_book, reading)],
        }
        for reading in readings
    ]
    try:
        observed = trace(house_book(), list(readings))
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "trace() raised %s: %s" % (type(exc).__name__, exc))

    if not isinstance(observed, list):
        fail("correctness", "trace() must return a list, got %r" % type(observed))
    if len(observed) != len(expected):
        fail(
            "correctness",
            "trace() returned %d rows, expected %d" % (len(observed), len(expected)),
        )
    for got, want in zip(observed, expected):
        if not isinstance(got, dict):
            fail("correctness", "row is not a dict: %r" % (got,))
        if got.get("reading") != want["reading"]:
            fail("correctness", "row order/id mismatch: %r vs %r" % (got, want))
        if list(got.get("rules", [])) != want["rules"]:
            fail(
                "correctness",
                "rules mismatch for %s: %r expected %r"
                % (want["reading"], got.get("rules"), want["rules"]),
            )

    # also check the untouched neighbours still behave
    if preview_mod.sample_check(house_book()) != []:
        fail("correctness", "preview.sample_check regressed")
    if preview_mod.zone_summary(house_book())["vents"] != ["vent-warm"]:
        fail("correctness", "preview.zone_summary regressed")

    # ---- instrumentation -------------------------------------------------
    original = selectors_mod.compile_selector
    tally = {"n": 0}

    def counting_compile_selector(expression):
        tally["n"] += 1
        return original(expression)

    for info in pkgutil.iter_modules(glasshouse.__path__):
        importlib.import_module("glasshouse." + info.name)

    patched = []
    for name, module in list(sys.modules.items()):
        if name != "glasshouse" and not name.startswith("glasshouse."):
            continue
        if getattr(module, "compile_selector", None) is original:
            setattr(module, "compile_selector", counting_compile_selector)
            patched.append(module)

    workload_book = house_book()  # built before counting starts
    tally["n"] = 0
    try:
        preview_mod.trace(workload_book, list(readings))
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "trace() raised on the workload: %s" % exc)
    finally:
        for module in patched:
            setattr(module, "compile_selector", original)

    count = tally["n"]
    print("readings=%d rules=%d" % (len(readings), len(workload_book)))
    print("compile_selector calls during trace(): %d (threshold <= %d)" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
