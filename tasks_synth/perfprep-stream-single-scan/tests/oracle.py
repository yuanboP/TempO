
"""Oracle for perfprep-stream-single-scan.

Functional gate: every key must equal the existing statistic, plus the empty source.

Cost gate: source reads, instrumented from outside.
"""

import sys

THRESHOLD = 2


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from csvscan import Source
    import csvscan.stats as stats
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(stats, "profile"):
    emit("FAIL(correctness)", "csvscan.stats.profile is not defined")

profile = stats.profile

CALLS = {"read": 0}
_original_read = Source.read


def _counting_read(self):
    CALLS["read"] += 1
    return _original_read(self)


HEADER = ["name", "amount", "score"]


def build():
    rows = []
    for i in range(4000):
        rows.append([f"name-{i % 97}", str((i * 13) % 1000), str((i * 7) % 53)])
    return Source(HEADER, rows)


source = build()
WANTED = ["rows", "sum", "max", "min", "distinct"]

# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
source2 = build()
Source.read = _counting_read
CALLS["read"] = 0
profile(source2, "amount", WANTED)
observed = CALLS["read"]
Source.read = _original_read

# ---------------------------------------------------------------- functional gate
expected = {
    "rows": stats.row_count(source),
    "sum": stats.column_sum(source, "amount"),
    "max": stats.column_max(source, "amount"),
    "min": stats.column_min(source, "amount"),
    "distinct": stats.distinct_count(source, "amount"),
}

try:
    got = profile(source, "amount", WANTED)
except Exception as exc:
    emit("FAIL(correctness)", f"profile raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "profile should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected keys {sorted(expected)}, got {sorted(got)}")
for key, want in expected.items():
    if got[key] != want:
        emit("FAIL(correctness)", f"{key}: expected {want!r}, got {got[key]!r}")

other = profile(source, "score", ["distinct"])
if set(other) != {"distinct"} or other["distinct"] != stats.distinct_count(source, "score"):
    emit("FAIL(correctness)", "a subset should give exactly the names asked for")

if profile(source, "amount", []) != {}:
    emit("FAIL(correctness)", "an empty selection should give an empty dict")

try:
    profile(source, "amount", ["median"])
except ValueError:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"an unknown statistic raised {exc!r}, expected ValueError")
else:
    emit("FAIL(correctness)", "an unknown statistic should raise ValueError")

blank = profile(Source(HEADER, []), "amount", WANTED)
if blank["rows"] != 0 or blank["sum"] != 0 or blank["distinct"] != 0:
    emit("FAIL(correctness)", "an empty source should report zeroes")
if blank["max"] is not None or blank["min"] is not None:
    emit("FAIL(correctness)", "an empty source should report None for max and min")

print(f"NOTE source reads for one profile of {len(source2)} rows: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
