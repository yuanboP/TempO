
"""Oracle for perfprep-probekit-script-declared-registers.

Functional gate: one entry per distinct name, offsets agreeing with the set's own
name map; repeats collapsed; the empty list; an undeclared name.

Cost gate: declaration-order steps, instrumented from outside. A register set builds
its name map when it is declared, so resolving a name should not walk the script.
"""

import sys

THRESHOLD = 2000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from probekit import Register, RegisterSet, UnknownRegister
    import probekit.script as script
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(script, "offsets_of"):
    emit("FAIL(correctness)", "probekit.script.offsets_of is not defined")

offsets_of = script.offsets_of

CALLS = {"step": 0}
_original_order = RegisterSet.order


def _counting_order(self):
    for register in _original_order(self):
        CALLS["step"] += 1
        yield register


def build():
    return RegisterSet([Register(f"r{i}", i * 4, writable=(i % 3 != 0))
                        for i in range(400)])


NAMES = [f"r{i}" for i in range(0, 400, 3)] + ["r7", "r7", "r399"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
RegisterSet.order = _counting_order
CALLS["step"] = 0
offsets_of(build(), NAMES)
observed = CALLS["step"]
RegisterSet.order = _original_order

# ---------------------------------------------------------------- functional gate
registers = build()
expected = {}
for name in NAMES:
    if name not in expected:
        expected[name] = registers.named(name).offset

try:
    got = offsets_of(registers, NAMES)
except Exception as exc:
    emit("FAIL(correctness)", f"offsets_of raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "offsets_of should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} names, got {len(got)}")
for name, want in expected.items():
    if got[name] != want:
        emit("FAIL(correctness)", f"{name}: expected {want}, got {got[name]}")

if len(NAMES) == len(set(NAMES)):
    emit("FAIL(correctness)", "the workload should repeat a name")

if offsets_of(registers, []) != {}:
    emit("FAIL(correctness)", "an empty name list should give an empty dict")

try:
    offsets_of(registers, ["never-declared"])
except UnknownRegister:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"undeclared name raised {exc!r}, expected UnknownRegister")
else:
    emit("FAIL(correctness)", "an undeclared name should raise UnknownRegister")

print(f"NOTE declaration-order steps for {len(set(NAMES))} names "
      f"over {len(registers)} registers: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
