
"""Oracle for perfprep-grainstore-sync-manifest.

Functional gate: one line per bin in admission order, agreeing with the package's
own single-bin entry; the empty silo.

Cost gate: sensor probes, instrumented from outside. A bin is measured when it is
admitted and the silo keeps that reading, which is what the capacity report already
relies on.
"""

import sys
import types

THRESHOLD = 5


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from grainstore import Silo
    import grainstore.manifest as manifest
    import grainstore.sensing as sensing
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(manifest, "manifest_lines"):
    emit("FAIL(correctness)", "grainstore.manifest.manifest_lines is not defined")

manifest_lines = manifest.manifest_lines

CALLS = {"probe": 0}


def instrument(module, attribute, key):
    """Wrap a module function, rebinding everyone who imported it by name."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


def build():
    silo = Silo()
    for i in range(200):
        layers = [{"depth": 5 + (j % 7), "moisture": 10.0 + (i + j) % 9}
                  for j in range(40)]
        silo.admit(f"bin-{i}", layers)
    return silo


# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
silo_cost = build()
instrument(sensing, "take_reading", "probe")
CALLS["probe"] = 0
manifest_lines(silo_cost)
observed = CALLS["probe"]

# ---------------------------------------------------------------- functional gate
silo = build()
expected = [manifest.entry(silo, b) for b in silo.bins()]

try:
    got = manifest_lines(silo)
except Exception as exc:
    emit("FAIL(correctness)", f"manifest_lines raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "manifest_lines should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} lines, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if tuple(have) != tuple(want):
        emit("FAIL(correctness)", f"line {i}: expected {want}, got {tuple(have)}")

if [line[0] for line in got] != silo.bins():
    emit("FAIL(correctness)", "the manifest should be in admission order")

if manifest_lines(Silo()) != []:
    emit("FAIL(correctness)", "an empty silo should give an empty manifest")

print(f"NOTE sensor probes for a {len(silo)}-bin manifest: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
