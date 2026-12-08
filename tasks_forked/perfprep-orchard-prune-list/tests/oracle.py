import io, json, os, subprocess, sys

THRESHOLD = 5

def verdict(tag, note=""):
    if note:
        print(note)
    print(tag)
    sys.exit(0 if tag == "PASS(efficient)" else 1)

# repo root, not this file's dir: the oracle lives in /tests, the repo in /app
root = (os.environ.get("PYTHONPATH", "").split(os.pathsep)[0] or os.getcwd())
if root not in sys.path:
    sys.path.insert(0, root)

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py"],
    cwd=root, capture_output=True, text=True,
)
if proc.returncode != 0:
    verdict("FAIL(correctness)", "package tests failed:\n" + proc.stdout + proc.stderr)

try:
    from orchard import canopy, loader, report
except Exception as exc:
    verdict("FAIL(correctness)", "import failed: %r" % (exc,))

# ---- functional gate -------------------------------------------------------
canopy.forget()
blocks = loader.sample_orchard()
expected = {}
for block in blocks:
    survey = canopy.survey_block(block)
    rows = []
    for row, tree in block.all_trees():
        lit = survey.exposure[tree.id]
        if lit < block.prune_threshold:
            rows.append({"tree": tree.id, "exposure": lit, "row": row.index})
    rows.sort(key=lambda e: (e["exposure"], e["tree"]))
    expected[block.key] = rows

canopy.forget()
blocks = loader.sample_orchard()
try:
    produced = report.harvest_report(blocks)
except Exception as exc:
    verdict("FAIL(correctness)", "harvest_report raised: %r" % (exc,))

if not isinstance(produced, list) or len(produced) != len(blocks):
    verdict("FAIL(correctness)", "harvest_report did not return one entry per block")

for entry in produced:
    if "prune_list" not in entry:
        verdict("FAIL(correctness)", "entry %r has no prune_list" % (entry.get("block"),))
    for key in ("block", "name", "trees", "bands", "rows"):
        if key not in entry:
            verdict("FAIL(correctness)", "entry lost pre-existing key %r" % (key,))
    if len(entry["rows"]) != 6 or entry["trees"] != 48:
        verdict("FAIL(correctness)", "pre-existing report values changed")
    got = entry["prune_list"]
    want = expected[entry["block"]]
    if json.dumps(got, sort_keys=True) != json.dumps(want, sort_keys=True):
        verdict(
            "FAIL(correctness)",
            "prune_list mismatch for %s\n  got  %s\n  want %s"
            % (entry["block"], json.dumps(got)[:400], json.dumps(want)[:400]),
        )
    if len(want) == 0:
        verdict("FAIL(correctness)", "fixture degenerate: empty prune_list")

# ---- cost gate -------------------------------------------------------------
calls = {"n": 0}
real_scan = canopy._scan_rows

def counted(block):
    calls["n"] += 1
    return real_scan(block)

canopy._scan_rows = counted
canopy.forget()
fresh = loader.sample_orchard()
try:
    report.harvest_report(fresh)
finally:
    canopy._scan_rows = real_scan

observed = calls["n"]
print("canopy scans on first harvest_report: %d (threshold <= %d)" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
