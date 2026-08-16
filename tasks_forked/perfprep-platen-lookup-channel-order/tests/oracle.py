
"""Oracle for perfprep-platen-lookup-channel-order.

Functional gate: one dict per document in order, agreeing with the package's own
single-document describe; the empty list; an unregistered template.

Cost gate: layout derivations, instrumented from outside. The package caches a
derived layout per template, which is what the press queue already relies on.
"""

import sys
import types

THRESHOLD = 12


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from platen import Frame, Template, UnknownTemplate
    import platen.layouts as layouts
    import platen.proof as proof
    from platen.templates import register
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(proof, "describe_all"):
    emit("FAIL(correctness)", "platen.proof.describe_all is not defined")

describe_all = proof.describe_all

CALLS = {"derive": 0}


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


def deep_frame(prefix, depth, width):
    """A frame tree deep enough that walking it is not free."""
    if depth == 0:
        return Frame(f"{prefix}-leaf", 10, 10)
    kids = [deep_frame(f"{prefix}-{i}", depth - 1, width) for i in range(width)]
    return Frame(f"{prefix}-d{depth}", 100, 100, kids)


TEMPLATES = ["form", "receipt", "ticket", "poster", "card", "tag"]
for name in TEMPLATES:
    register(Template(name, deep_frame(name, 4, 3)))

DOCUMENTS = []
for i in range(300):
    name = TEMPLATES[i % len(TEMPLATES)]
    fields = [f"{name}-leaf", f"{name}-d4", f"{name}-0-d3", "absent-field"]
    DOCUMENTS.append({"template": name, "fields": fields})

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
instrument(layouts, "derive", "derive")
CALLS["derive"] = 0
describe_all(DOCUMENTS)
observed = CALLS["derive"]

# ---------------------------------------------------------------- functional gate
expected = [proof.describe(d) for d in DOCUMENTS]

try:
    got = describe_all(DOCUMENTS)
except Exception as exc:
    emit("FAIL(correctness)", f"describe_all raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "describe_all should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} results, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if have != want:
        emit("FAIL(correctness)", f"document {i}: expected {want}, got {have}")

if not any(expected):
    emit("FAIL(correctness)", "the workload should place some fields")
if not any("absent-field" not in d for d in expected):
    emit("FAIL(correctness)", "a field with no frame should be left out")

if describe_all([]) != []:
    emit("FAIL(correctness)", "an empty list should give an empty list")

try:
    describe_all([{"template": "never-registered", "fields": ["x"]}])
except UnknownTemplate:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"unknown template raised {exc!r}, expected UnknownTemplate")
else:
    emit("FAIL(correctness)", "an unregistered template should raise UnknownTemplate")

print(f"NOTE layout derivations for {len(DOCUMENTS)} documents "
      f"over {len(TEMPLATES)} templates: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
