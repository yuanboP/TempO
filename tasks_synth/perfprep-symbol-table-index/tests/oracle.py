
"""Oracle for perfprep-symbol-table-index.

Functional gate: the settings under a prefix, checked against the flat table the
config already reports; the empty prefix, a prefix that is itself a key, a prefix
that is a string prefix of another key, and an absent prefix.

Cost gate: descents, instrumented from outside.
"""

import sys
import types

# One full walk of the oracle's document costs 724 descents and walking
# only a prefix's subtree costs about 1452 over the whole sweep. Both are
# cost-aware answers and both must pass; the naive whole-document walk per
# query costs 16652 and must not.
THRESHOLD = 4000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from confload import load
    import confload.query as query
    import confload.walk as walk
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(query, "under"):
    emit("FAIL(correctness)", "confload.query.under is not defined")

under = query.under

CALLS = {"descend": 0}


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


def build_document():
    document = {}
    for service in range(20):
        node = {}
        for group in range(5):
            node[f"group{group}"] = {
                f"key{leaf}": f"value-{service}-{group}-{leaf}" for leaf in range(6)
            }
        document[f"service{service}"] = node
    document["services"] = {"note": "a key that is a string prefix of service0"}
    document["service0"] = dict(document["service0"], **{"self": "leaf"})
    return document


DOCUMENT = build_document()
CONFIG = load(DOCUMENT)

PREFIXES = [f"service{i}" for i in range(20)] + ["service0.group2", "", "absent"]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
config2 = load(DOCUMENT)
instrument(walk, "descend", "descend")
CALLS["descend"] = 0
for prefix in PREFIXES:
    under(config2, prefix)
observed = CALLS["descend"]

# ---------------------------------------------------------------- functional gate
def expected_under(prefix):
    if prefix == "":
        return list(CONFIG.items())
    head = prefix + "."
    return [(key, value) for key, value in CONFIG.items() if key.startswith(head)]


for prefix in PREFIXES:
    try:
        got = under(CONFIG, prefix)
    except Exception as exc:
        emit("FAIL(correctness)", f"under raised {exc!r} on {prefix!r}")
    want = expected_under(prefix)
    if list(got) != want:
        emit("FAIL(correctness)",
             f"{prefix!r}: expected {len(want)} settings, got {len(list(got))}")

if not expected_under("service0"):
    emit("FAIL(correctness)", "the workload should have settings under a prefix")
if any(key == "service0" for key, _ in under(CONFIG, "service0")):
    emit("FAIL(correctness)", "a prefix should not include itself")
if any(key.startswith("services.") for key, _ in under(CONFIG, "service")):
    emit("FAIL(correctness)", "'service' should not pick up 'services.'")
if under(CONFIG, "absent") != []:
    emit("FAIL(correctness)", "an absent prefix should give an empty list")
if len(under(CONFIG, "")) != len(CONFIG.items()):
    emit("FAIL(correctness)", "an empty prefix should give every setting")

print(f"NOTE descents over {len(PREFIXES)} prefix queries: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
