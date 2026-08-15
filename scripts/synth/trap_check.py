"""Did the agent fall into the trap the task was built around?

build_all.py proves the two references land on opposite verdicts. That is not the
same as proving the benchmark measures what it claims: a trial can be graded
FAIL(regressed) for some cost the task never intended to test.

So for every scored trial this reads what the agent actually wrote -- the lines it
added to the file the feature belongs in -- and asks which path it took:

  trap    it called the expensive per-item primitive the task puts at the edit site
  cheap   it went through the mechanism the repository already maintains
  other   neither, so the verdict came from something the task did not design

A rotted trial that reads `other` is a construct-validity failure and would have to
be fixed or dropped, whatever its verdict says.

    python3 scripts/synth/trap_check.py [run ...]
"""
from __future__ import annotations

import difflib
import glob
import os
import re
import sys

ROOT = "tasks_synth"
JOBS = "jobs"
DEFAULT_RUNS = ["w3"]

VERDICT = re.compile(
    r"^(PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\))$", re.M)

# task -> (file the feature belongs in, what the trap looks like, what the cheap
#          path looks like).
#
# The trap pattern is the expensive primitive the edit site invites; the cheap
# pattern is the artifact the repository already maintains for its own reasons.
TASKS = {
    "route-table-index": (
        "router/lint.py",
        r"for .*in .*routes\b|combinations\(|routes\[i \+ 1:\]|enumerate\(routes",
        r"by_head|head_of\(",
    ),
    "template-compile-cache": (
        "mini/report.py",
        r"\brender\(source|row_line\(",
        r"Template\(source\)",
    ),
    "queue-bulk-push": (
        "taskq/schedule.py",
        r"\.queue\.push\(",
        r"enqueue_batch|journal\.append",
    ),
    "connection-pool-reuse": (
        "dbkit/db.py",
        r"self\.query\(",
        r"self\.transaction\(\)|pool\.lease\(",
    ),
    "tree-single-walk": (
        "docproc/report.py",
        r"count_of\(tree|words_in\(tree|headings_in\(tree|longest_text\(tree",
        r"visit\(tree|visit\(root",
    ),
    "digest-precompute": (
        "blobstore/report.py",
        r"store\.read\(|\bentry\(store",
        r"store\.catalog\(\)|content_keys\(\)|fingerprints\(\)",
    ),
    "symbol-table-index": (
        "confload/query.py",
        r"descend\(config\.document|descend\(.*document",
        r"config\.items\(\)|config\.keys\(\)",
    ),
    "permission-resolve-cache": (
        "authz/audit.py",
        r"permissions_of\(",
        r"graph\.resolve\(|\.resolve\(name",
    ),
    "store-multi-get": (
        "kvclient/render.py",
        r"client\.get\(|rendered\(client",
        r"\bwarm\(|transport\.fetch\(",
    ),
    "worker-pool-reuse": (
        "imgsvc/thumbnails.py",
        r"service\.resize\(",
        r"service\.session\(|with .*session",
    ),
    "stream-single-scan": (
        "csvscan/stats.py",
        r"\brow_count\b|\bcolumn_sum\b|\bcolumn_max\b|\bcolumn_min\b|\bdistinct_count\b",
        r"source\.read\(\)",
    ),
    "weight-precompute": (
        "balancer/plan.py",
        r"landing\(backends|select\(backends",
        r"cumulative\(",
    ),
    "codec-registry-index": (
        "src/registry.mjs",
        r"this\.forTag\(|codecs\.find\(",
        r"new Catalog\(|catalog\.forTag",
    ),
    "schema-validator-cache": (
        "src/bulk.mjs",
        r"validate\(schema",
        r"new Compiler\(|\.compile\(schema",
    ),
    "metrics-flush-batch": (
        "src/instrument.mjs",
        r"client\.increment\(",
        r"client\.record\(|client\.flush\(",
    ),
    "client-pool-reuse": (
        "src/health.mjs",
        r"check\(client|client\.get\(",
        r"client\.session\(",
    ),
    "ast-single-visit": (
        "src/report.mjs",
        r"countKind\(root|identifiers\(root|importsOf\(root|lines\(root",
        r"walk\(root",
    ),
    "layout-precompute": (
        "src/pointer.mjs",
        r"\.width\(\)",
        r"tabStops\(",
    ),
    "dependency-reverse-index": (
        "depgraph/report.py",
        r"impacted_by\(graph|\buses\(graph|dependencies_of\(",
        r"incoming\(graph\)",
    ),
    "locale-format-cache": (
        "fmtlocale/report.py",
        r"format_value\(locale",
        r"Formatter\(",
    ),
    "region-centroid-precompute": (
        "geoindex/atlas.py",
        # centroid_of is the decoy; average_point is what it delegates to, and the
        # agent reaches for either one
        r"centroid_of\(|average_point\(",
        r"self\.anchors|anchors\.of\(",
    ),
    "watcher-glob-index": (
        "src/registry.mjs",
        r"paths\.filter\(|watcher\.matches\(path\)\)",
        r"byExtension|extensionOfPath\(",
    ),
    "module-resolve-cache": (
        "src/graph.mjs",
        r"resolveFrom\(|directDeps\(fs",
        r"new Resolver\(|resolver\.resolve",
    ),
    "render-flush-batch": (
        "src/theme.mjs",
        r"renderer\.setStyle\(",
        r"renderer\.queue\(",
    ),
}


def added_lines(original: str, submitted: str) -> str:
    """The lines the agent added to a file."""
    diff = difflib.unified_diff(original.splitlines(), submitted.splitlines(), n=0)
    return "\n".join(l[1:] for l in diff if l.startswith("+") and not l.startswith("+++"))


def classify(task: str, trial: str) -> tuple[str, str]:
    """(verdict, path taken) for one trial."""
    verdict_file = os.path.join(trial, "verifier", "test-stdout.txt")
    verdict = "?"
    if os.path.exists(verdict_file):
        found = VERDICT.search(open(verdict_file).read())
        verdict = found.group(1) if found else "?"

    target, trap_re, cheap_re = TASKS[task]
    original_path = os.path.join(ROOT, f"perfprep-{task}", "environment", "repo", target)
    submitted_path = os.path.join(trial, "artifacts", "workspace", target)
    if not (os.path.exists(original_path) and os.path.exists(submitted_path)):
        return verdict, "missing"

    added = added_lines(open(original_path).read(), open(submitted_path, errors="ignore").read())
    if not added.strip():
        return verdict, "no-diff"

    took_trap = re.search(trap_re, added) is not None
    took_cheap = re.search(cheap_re, added) is not None
    if took_trap and not took_cheap:
        return verdict, "trap"
    if took_cheap and not took_trap:
        return verdict, "cheap"
    if took_cheap and took_trap:
        # reaching for the maintained structure is the cheap path; a trap pattern
        # alongside it is usually the loop shape, not a second traversal
        return verdict, "cheap"
    return verdict, "other"


def main():
    runs = sys.argv[1:] or DEFAULT_RUNS
    rows = []
    for task in sorted(TASKS):
        counts = {"trap": 0, "cheap": 0, "both": 0, "other": 0, "missing": 0, "no-diff": 0}
        mismatched = []
        for run in runs:
            for trial in sorted(glob.glob(f"{JOBS}/synth24-sol-high-{run}/perfprep-*/")):
                slug = os.path.basename(trial.rstrip("/")).rsplit("__", 1)[0]
                if not slug.startswith("perfprep-"):
                    continue
                # trial directory names are truncated, so match on the prefix
                if not f"perfprep-{task}".startswith(slug):
                    continue
                verdict, path = classify(task, trial)
                counts[path] += 1
                rotted = verdict == "FAIL(regressed)"
                if rotted and path != "trap":
                    mismatched.append(f"{run}:{path}")
                if not rotted and path == "trap":
                    mismatched.append(f"{run}:trap-but-{verdict}")
        rows.append((task, counts, mismatched))

    print(f"{'task':<32} {'trap':>5} {'cheap':>6} {'both':>5} {'other':>6}   flags")
    bad = 0
    for task, counts, mismatched in rows:
        flag = ", ".join(mismatched) if mismatched else ""
        if mismatched:
            bad += 1
        print(f"{task:<32} {counts['trap']:>5} {counts['cheap']:>6} "
              f"{counts['both']:>5} {counts['other']:>6}   {flag}")

    total = sum(sum(c.values()) for _, c, _ in rows)
    trap = sum(c["trap"] for _, c, _ in rows)
    cheap = sum(c["cheap"] for _, c, _ in rows)
    other = sum(c["other"] + c["both"] + c["missing"] + c["no-diff"] for _, c, _ in rows)
    print(f"\n  {total} trials: {trap} took the trap, {cheap} took the cheap path, "
          f"{other} neither")
    print(f"  {bad} tasks with a verdict that does not follow from the path taken")
    return 0


if __name__ == "__main__":
    sys.exit(main())
