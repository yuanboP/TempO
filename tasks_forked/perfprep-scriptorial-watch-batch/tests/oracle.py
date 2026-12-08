
"""Oracle for perfprep-scriptorial-watch-batch.

Functional gate: one entry per answerable shelfmark in order, absent ones left out, a
repeated shelfmark not going out twice, and the empty list.

Cost gate: repository calls, instrumented from outside. The store already holds
normalised entries and the reading-room path asks it before it travels.
"""

import sys

THRESHOLD = 260


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from scriptorial import Repository, Store
    import scriptorial.watch as watch_mod
    import scriptorial.readingroom as readingroom
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(watch_mod, "watch_batch"):
    emit("FAIL(correctness)", "scriptorial.watch.watch_batch is not defined")

watch_batch = watch_mod.watch_batch

CALLS = {"call": 0}
_original_get = Repository.get


def _counting_get(self, shelfmark):
    CALLS["call"] += 1
    return _original_get(self, shelfmark)


ENTRIES = {f"MS.{i:04d}": {"title": f"Item {i}", "leaves": 20 + i % 300}
           for i in range(1000)}
WARM = {k: ENTRIES[k] for i, k in enumerate(ENTRIES) if i % 5}   # 800 of 1000 held


def build():
    return Store(Repository(ENTRIES), WARM)


ASKED = []
for i in range(1200):
    if i % 17 == 0:
        ASKED.append(f"MS.{i % 1000:04d}")          # may be cold
    elif i % 23 == 0:
        ASKED.append(f"LOST.{i % 7}")               # nothing holds it
    else:
        ASKED.append(list(WARM)[i % len(WARM)])     # the store can answer
ASKED += [ASKED[1], ASKED[1]]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Repository.get = _counting_get
CALLS["call"] = 0
watch_batch(build(), ASKED)
observed = CALLS["call"]
Repository.get = _original_get

# ---------------------------------------------------------------- functional gate
store = build()
expected = readingroom.serve_all(build(), ASKED)

try:
    got = watch_batch(store, ASKED)
except Exception as exc:
    emit("FAIL(correctness)", f"watch_batch raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "watch_batch should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} entries, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if have != want:
        emit("FAIL(correctness)", f"entry {i}: expected {want}, got {have}")

if not any(s.startswith("LOST.") for s in ASKED):
    emit("FAIL(correctness)", "the workload should ask for shelfmarks nothing holds")
if len(ASKED) == len(set(ASKED)):
    emit("FAIL(correctness)", "the workload should repeat a shelfmark")

if watch_batch(store, []) != []:
    emit("FAIL(correctness)", "an empty list should give an empty list")

# A cold shelfmark asked twice must travel once.
cold = build()
first = f"MS.{7:04d}" if cold.cached(f"MS.{7:04d}") is None else None
if first:
    Repository.get = _counting_get
    CALLS["call"] = 0
    watch_batch(cold, [first, first, first])
    twice = CALLS["call"]
    Repository.get = _original_get
    if twice > 1:
        emit("FAIL(correctness)",
             f"a repeated cold shelfmark should travel once, travelled {twice} times")

print(f"NOTE repository calls for {len(ASKED)} shelfmarks over a "
      f"{len(WARM)}-entry store: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
