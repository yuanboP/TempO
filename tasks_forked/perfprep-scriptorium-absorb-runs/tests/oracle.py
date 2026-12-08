
"""Oracle for perfprep-scriptorium-absorb-runs.

Functional gate: each run coded against the font as it stands at that point, codes in
document-wide first-seen order, the empty run, and the empty document.

Cost gate: code assignments, instrumented from outside. A font keeps the glyphs it has
been given and absorbs only what a run adds, which is what the paging path already does.
"""

import sys

THRESHOLD = 4000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from scriptorium import Font
    from scriptorium.font import cast_font
    import scriptorium.proof as proof
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(proof, "proof_runs"):
    emit("FAIL(correctness)", "scriptorium.proof.proof_runs is not defined")

proof_runs = proof.proof_runs

CALLS = {"assign": 0}
_original_assign = Font.assign


def _counting_assign(self, glyph):
    CALLS["assign"] += 1
    return _original_assign(self, glyph)


ALPHABET = [chr(0x0250 + i) for i in range(600)]
RUNS = []
for i in range(400):
    if i % 53 == 0:
        RUNS.append([])
        continue
    RUNS.append([ALPHABET[(i * 7 + j) % len(ALPHABET)] for j in range(1 + i % 9)])

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
Font.assign = _counting_assign
CALLS["assign"] = 0
proof_runs(RUNS)
observed = CALLS["assign"]
Font.assign = _original_assign

# ---------------------------------------------------------------- functional gate
expected = []
running = Font("expected")
for run in RUNS:
    running.absorb(run)
    expected.append([running.code(g) for g in run])

try:
    got = proof_runs(RUNS)
except Exception as exc:
    emit("FAIL(correctness)", f"proof_runs raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "proof_runs should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} runs, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if list(have) != want:
        emit("FAIL(correctness)", f"run {i}: expected {want}, got {list(have)}")

# The codes must be the document-wide ones, not per-run ones.
if cast_font(RUNS).glyphs != running.glyphs:
    emit("FAIL(correctness)", "the expectation disagrees with the package's own caster")
if not any(run == [] for run in RUNS):
    emit("FAIL(correctness)", "the workload should include an empty run")

if proof_runs([]) != []:
    emit("FAIL(correctness)", "an empty document should give an empty list")

print(f"NOTE code assignments over {len(RUNS)} runs "
      f"carrying {len(running)} distinct glyphs: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
