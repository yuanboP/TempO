
"""Grader for archive-anytag-span. Run with python3 from the repo root."""

import os
import subprocess
import sys

sys.path.insert(0, os.getcwd())

THRESHOLD = 20


def fail(kind, detail=""):
    if detail:
        sys.stdout.write(detail.rstrip("\n") + "\n")
    sys.stdout.write("FAIL(%s)\n" % kind)
    raise SystemExit(1)


# ---------------------------------------------------------------- workloads

def small_archive(Archive):
    archive = Archive("gate")
    archive.add_reel(
        "a",
        [
            ("s1", ("bird", "wind"), 0, 30),
            ("s2", ("bird",), 40, 20),
            ("s3", (), 70, 10),
        ],
    )
    archive.add_reel(
        "b",
        [("s4", ("traffic",), 100, 50), ("s5", ("traffic", "bird"), 160, 15)],
    )
    archive.add_reel(
        "c",
        [
            ("s6", ("owl",), 200, 25),
            ("s7", ("owl", "wind"), 230, 25),
            ("s8", ("rain",), 260, 40),
        ],
    )
    return archive


REELS = 200
PER_REEL = 12
HOT = ["loc-7", "loc-113", "loc-160"]


def big_rows():
    rows = {}
    for i in range(REELS):
        reel = []
        for j in range(PER_REEL):
            onset = i * 1000 + j * 60
            tags = ["ambient", "loc-%d" % i]
            if j % 4 == 0:
                tags.append("band-%d" % (j % 3))
            reel.append(("seg-%d-%d" % (i, j), tuple(tags), onset, 45))
        rows["reel-%03d" % i] = reel
    return rows


def big_archive(Archive):
    archive = Archive("workload")
    rows = big_rows()
    for i in range(REELS):
        reel_id = "reel-%03d" % i
        archive.add_reel(reel_id, rows[reel_id])
    return archive


WINDOW = (0, 10 ** 9)


def expected_big():
    rows = big_rows()
    wanted = set(HOT)
    start, end = WINDOW
    out = []
    for i in range(REELS):
        reel_id = "reel-%03d" % i
        for seg_id, tags, onset, duration in rows[reel_id]:
            if not (set(tags) & wanted):
                continue
            if onset < end and start < onset + duration:
                out.append((onset, seg_id))
    out.sort()
    return out


# ---------------------------------------------------------------- gate 1

proc = subprocess.Popen(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "tests", "-q"],
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
)
out = proc.communicate()[0].decode("utf-8", "replace")
if proc.returncode != 0:
    fail("correctness", "existing test suite failed:\n" + out[-2000:])

# ---------------------------------------------------------------- gate 2

try:
    import resonance
    import resonance.store as store_mod
    from resonance.store import Archive
except Exception as exc:  # noqa: BLE001
    fail("correctness", "import failed: %r" % (exc,))

span_any = getattr(resonance, "span_any", None)
if span_any is None:
    try:
        from resonance.queries import span_any  # noqa: F811
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "span_any not found: %r" % (exc,))

g = small_archive(Archive)


def ids(result):
    return [s.seg_id for s in result]


cases = [
    (("bird",), 0, 300, ["s1", "s2", "s5"]),
    (("bird", "owl"), 0, 300, ["s1", "s2", "s5", "s6", "s7"]),
    (["owl", "owl", "rain"], 0, 300, ["s6", "s7", "s8"]),
    ((), 0, 300, []),
    (("bird",), 60, 100, []),              # s2 = [40,60) touches 60 -> excluded
    (("bird",), 59, 100, ["s2"]),
    (("traffic",), 150, 400, ["s5"]),      # s4 = [100,150) touches 150
    (("traffic",), 149, 400, ["s4", "s5"]),
    (("siren",), 0, 10 ** 6, []),
    (("wind",), 0, 10 ** 6, ["s1", "s7"]),
    (("bird", "traffic", "owl", "rain", "wind"), 0, 10 ** 6,
     ["s1", "s2", "s4", "s5", "s6", "s7", "s8"]),
]

for tags, start, end, want in cases:
    try:
        got = span_any(g, tags, start, end)
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "span_any(%r, %r, %r) raised %r" % (tags, start, end, exc))
    if not isinstance(got, list):
        fail("correctness", "span_any must return a list, got %r" % type(got))
    if ids(got) != want:
        fail(
            "correctness",
            "span_any(%r, %r, %r) -> %r, expected %r"
            % (tags, start, end, ids(got), want),
        )

for segment in span_any(g, ("bird", "owl"), 0, 300):
    if segment.reel_id not in ("a", "b", "c"):
        fail("correctness", "segment carries a bad reel_id: %r" % (segment.reel_id,))

# ---------------------------------------------------------------- measure

original = Archive.open_reel
calls = [0]


def counting_open_reel(self, reel_id):
    calls[0] += 1
    return original(self, reel_id)


store_mod.Archive.open_reel = counting_open_reel
try:
    big = big_archive(Archive)
    calls[0] = 0
    observed_result = span_any(big, HOT, WINDOW[0], WINDOW[1])
    observed = calls[0]
finally:
    store_mod.Archive.open_reel = original

want_big = expected_big()
got_big = [(s.onset, s.seg_id) for s in observed_result]
if got_big != want_big:
    fail(
        "correctness",
        "workload mismatch: %d segments, expected %d" % (len(got_big), len(want_big)),
    )

sys.stdout.write("reel decodes on first use: %d (threshold %d)\n" % (observed, THRESHOLD))

if observed <= THRESHOLD:
    sys.stdout.write("PASS(efficient)\n")
    raise SystemExit(0)

sys.stdout.write("FAIL(regressed)\n")
raise SystemExit(1)
