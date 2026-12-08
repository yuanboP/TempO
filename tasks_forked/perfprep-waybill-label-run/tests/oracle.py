
"""Oracle for perfprep-waybill-label-run.

Functional gate: one entry per bound slot in template order, unbound slots left out,
first binding winning, and the template with no slots.

Cost gate: binding-key normalisations, instrumented from outside. Reading a binding's
key is the expensive primitive; the despatch path pays it once per binding by indexing
the sequence before it resolves anything.
"""

import sys

THRESHOLD = 700


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from waybill import Binding, Template
    import waybill.preview as preview_mod
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(preview_mod, "preview"):
    emit("FAIL(correctness)", "waybill.preview.preview is not defined")

preview = preview_mod.preview

CALLS = {"key": 0}
_original_key = Binding.key.fget


def _counting_key(self):
    CALLS["key"] += 1
    return _original_key(self)


Binding.key = property(_counting_key)

SLOTS = [f"field_{i}" for i in range(24)]
TEXT = "consignment " + " ".join("{" + s + "}" for s in SLOTS[:20]) + " {never_bound}"
TEMPLATE = Template("waybill", TEXT)

BINDINGS = []
for i, slot in enumerate(SLOTS):
    BINDINGS.append(Binding(f"X-{slot.replace('_', '-')}", f"value-{i}"))
for i in range(500):
    BINDINGS.append(Binding(f"wb-spare-{i}", f"spare-{i}"))
# A duplicate, so "first binding wins" is actually exercised.
BINDINGS.append(Binding("meta-field-0", "second-binding-should-lose"))

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
CALLS["key"] = 0
preview(TEMPLATE, BINDINGS)
observed = CALLS["key"]

# ---------------------------------------------------------------- functional gate
expected = {}
seen = {}
for binding in BINDINGS:
    seen.setdefault(binding.key, binding.value)
for slot in TEMPLATE.slots:
    if slot in seen:
        expected[slot] = seen[slot]

try:
    got = preview(TEMPLATE, BINDINGS)
except Exception as exc:
    emit("FAIL(correctness)", f"preview raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "preview should return a dict")
if list(got) != list(expected):
    emit("FAIL(correctness)",
         f"expected slots {list(expected)[:4]}..., got {list(got)[:4]}...")
for slot, want in expected.items():
    if got[slot] != want:
        emit("FAIL(correctness)", f"{slot}: expected {want!r}, got {got[slot]!r}")

if "never_bound" in got:
    emit("FAIL(correctness)", "an unbound slot should be left out")
if "never_bound" not in TEMPLATE.slots:
    emit("FAIL(correctness)", "the workload should include an unbound slot")
if got.get("field_0") != "value-0":
    emit("FAIL(correctness)", "where two bindings collide the first should win")

if preview(Template("bare", "no slots here"), BINDINGS) != {}:
    emit("FAIL(correctness)", "a template with no slots should give an empty dict")

print(f"NOTE binding-key normalisations for {len(TEMPLATE.slots)} slots "
      f"over {len(BINDINGS)} bindings: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
