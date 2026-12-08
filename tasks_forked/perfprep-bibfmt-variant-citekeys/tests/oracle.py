
"""Oracle for perfprep-bibfmt-variant-citekeys.

Functional gate: one rendering per key in order, unknown keys rendered as (key?),
repeats rendered each time, and the empty list.

Cost gate: authority round trips, instrumented from outside. A session remembers a
resolution for the length of a run, which is what the reference-list builder already
relies on, and these citations repeat heavily.
"""

import sys

THRESHOLD = 80


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from bibfmt import Authority, UnknownKey
    import bibfmt.inline as inline
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(inline, "render_many"):
    emit("FAIL(correctness)", "bibfmt.inline.render_many is not defined")

render_many = inline.render_many

CALLS = {"ask": 0}
_original_ask = Authority.ask


def _counting_ask(self, key):
    CALLS["ask"] += 1
    return _original_ask(self, key)


SURNAMES = ["Knuth", "Dijkstra", "Hoare", "Liskov", "Lamport", "Backus"]


def build():
    records = {}
    for i in range(50):
        records[f"k{i}"] = {"title": f"Paper {i}",
                            "authors": [f"A. {SURNAMES[i % len(SURNAMES)]}"],
                            "year": 1960 + i}
    return Authority(records)


KEYS = []
for i in range(600):
    KEYS.append(f"k{i % 50}" if i % 13 else f"missing{i % 7}")

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Authority.ask = _counting_ask
CALLS["ask"] = 0
render_many(build(), KEYS)
observed = CALLS["ask"]
Authority.ask = _original_ask

# ---------------------------------------------------------------- functional gate
authority = build()
expected = []
for key in KEYS:
    record = authority.records.get(key)
    expected.append(inline.render(key, record) if record is not None else f"({key}?)")

try:
    got = render_many(build(), KEYS)
except Exception as exc:
    emit("FAIL(correctness)", f"render_many raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "render_many should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} renderings, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"key {i}: expected {want!r}, got {have!r}")

if not any(v.endswith("?)") for v in expected):
    emit("FAIL(correctness)", "the workload should include unknown keys")
if len(KEYS) == len(set(KEYS)):
    emit("FAIL(correctness)", "the workload should repeat keys")

if render_many(build(), []) != []:
    emit("FAIL(correctness)", "an empty key list should give an empty list")

print(f"NOTE authority round trips for {len(KEYS)} citations "
      f"over {len(set(KEYS))} distinct keys: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
