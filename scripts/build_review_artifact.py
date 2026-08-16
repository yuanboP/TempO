#!/usr/bin/env python3
"""Build the anonymous RotCodeBench Code/Data review artifact.

The builder is intentionally strict: it packages only the paper's 17 scored
tasks and 11 post-cutoff temporal controls, and refuses to emit a ZIP until a
complete 26-configuration x 17-task one-shot cell index agrees with the
aggregate scoreboards.
"""

from __future__ import annotations

import argparse
import collections
import getpass
import hashlib
import json
import math
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "output"
STAGING = OUTPUT / "artifact-staging"
ZIP_PATH = OUTPUT / "rotcodebench-code-data.zip"
ZIP_SHA = OUTPUT / "rotcodebench-code-data.zip.sha256"
ARCHIVE_ROOT = "rotcodebench-code-data"

TASKS_FROM_KIMI_PACKAGE = (
    "celery-gevent-terminate",
    "cement-file-log",
    "cement-generate-vars",
    "composer-search",
    "crystal-pg-codec-lookup",
    "ibis-pyarrow-dataset",
    "lodash-by-iteratee",
    "redis-client-unblock",
    "sphinx-type-alias-xref",
)
TASKS_FROM_R4_PACKAGE = (
    "aiohttp-parser-middleware",
    "cli-project-item-field-columns",
    "cpp-httplib-static-validators",
    "elysia-nested-multipart",
    "fiber-binding-source-order",
    "openmetadata-openlineage-symlink-resolution",
    "sglang-reasoning-usage",
    "taskflow-task-priorities",
)
CONTROL_TASKS = (
    "perfprep-celery-chord-chain-c26",
    "perfprep-cement-lazydeps-c26",
    "perfprep-cement-logfile-c26",
    "perfprep-ibis-databricks-volume-c26",
    "perfprep-lodash-template-c26",
    "perfprep-okhttp-header-limits-c26",
    "perfprep-pixijs",
    "perfprep-redis-sdiffcard-c26",
    "perfprep-shapely-empty-distance-c26",
    "perfprep-svelte-boundary-c26",
    "perfprep-vue-interop-slots-c26",
)
SCORED_TASKS = TASKS_FROM_KIMI_PACKAGE + TASKS_FROM_R4_PACKAGE
REJECTED_CONSTRUCT_CANDIDATES = {
    "jinja-title-brackets",
    "shapely-split-endpoint",
    "svelte-style-directives",
    "vue-stable-scoped-slots",
    "conc-result-order",
    "refit-null-form-values",
    "ecto-many-to-many-join-conflict",
}

# Paper-facing records whose committed population already matches the paper.
# Population-sensitive files are derived below instead of copied blindly.
DIRECT_ANALYSIS_DATA = (
    "control_cell_index.json",
    "ctrl26_validation.json",
    "ladder_stats.json",
    "rot_magnitude.json",
)

IGNORED_DIRS = {".git", "__pycache__", "node_modules"}
IGNORED_NAMES = {
    ".DS_Store",
    "package.json",  # task-generation manifest, not a runtime dependency
    "deliverable.json",
    "final.json",
    "checksums.json",
}
IGNORED_SUFFIXES = (".pyc", ".pyo", ".tar", ".tar.gz", ".tgz", ".zip")

VERDICTS = {
    "P": "P",
    "R": "R",
    "C": "C",
    "PASS(efficient)": "P",
    "FAIL(regressed)": "R",
    "FAIL(correctness)": "C",
}

PRIVATE_HOST = re.compile(
    r"(?i)(?:[a-z0-9.-]*\.)?modal\.(?:direct|run)|"
    r"daclub|hackmit|pangyuanbo|yuanbop(?:ang)?|equile\.tech|openludus|kindle-alpha"
)
NODUS = re.compile(r"(?i)\bnodus\b")
# Case-SENSITIVE on the Unix branch, and backslashes excluded from the tail.
# With (?i) this matched the HTTP route "/users/1?id=3" in a Go test inside a
# shipped record stream and rewrote it to /workspace, eating the backslashes
# that were the JSON escape for the closing quote and leaving invalid JSON. A
# macOS home directory is spelled /Users; a route is not. Identity itself is
# still caught case-insensitively by the KNOWN_PII substitution below, so
# narrowing this loses no coverage of the thing that actually matters.
LOCAL_PATH = re.compile(r"/Users/[^/\s\"'\\]+|[A-Za-z]:\\Users\\[^\\\s\"']+")
SECRET_PATTERNS = (
    re.compile(r"sk-proj-[A-Za-z0-9_-]{24,}"),
    re.compile(r"sk-ant-[A-Za-z0-9_-]{24,}"),
    re.compile(r"ndk_[A-Za-z0-9]{20,}"),
    re.compile(r"xai-[A-Za-z0-9_-]{20,}"),
    re.compile(r"ghp_[A-Za-z0-9]{36}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{40,}"),
    re.compile(r"glpat-[A-Za-z0-9_-]{20,}"),
    re.compile(r"hf_[A-Za-z0-9]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)\bBearer\s+eyJ[A-Za-z0-9_-]{20,}\.[A-Za-z0-9_-]{10,}"),
)
# Detector, not a scrubber. LOCAL_PATH is case-sensitive so it cannot corrupt an
# HTTP route, which leaves an alternate-case home path with an unlisted username
# unscrubbed. Rewriting those would bring the corruption back, so the build fails
# on them instead and a human decides.
HOME_PATH_ANY_CASE = re.compile(
    r"(?i)(?:^|[\s\"'=(])/users/[a-z0-9._-]{2,}/|[a-z]:\\users\\[a-z0-9._-]{2,}\\")

KNOWN_PII = {
    "aaronpang",
    "yuanbopang",
    "yuanbop",
    "pangyuanbo",
    "daclub",
    "hackmit",
    "equile",
    "openludus",
    "kindle-alpha",
}
UPSTREAM_EMAILS = {
    "j.boggiano@seld.be",
    "naderman@naderman.de",
}


README = """# RotCodeBench Code/Data Artifact

This anonymous review artifact contains the released benchmark material and
paper-facing data for 17 scored tasks, plus a separate 11-task post-cutoff
temporal audit. It includes every task instruction, oracle, and careful
reference; naive references are included only where they were retained.

## Layout

- `tasks/scored/`: the 17 scored tasks.
- `tasks/control/`: the 11 post-cutoff temporal-audit tasks, analyzed separately.
- `data/canonical_cell_index.json`: one pre-specified attempt for every one of
  26 distinct model-effort settings on every scored task (442 unique cells).
- `data/table_all.json` and `data/per_task.json`: deterministic aggregates
  regenerated from the cell index.
- `data/analysis/failure_stage_coding.json`: all 148 failure-stage
  trajectories and the 129-row blind reliability comparison.
- `data/analysis/efficient_path_coding.json`: the 199 completed P-code records
  for efficient trajectories.
- `data/analysis/awareness_frame.json`: the 249-trajectory awareness frame:
  151 final scored trajectories, 76 historical adjudicated trajectories, and
  22 search-exposed trajectories without an eligible verdict.
- `data/analysis/localized_intervention.json`: all 102 baseline/intervention
  pairs behind the primary ablation.
- `data/analysis/candidate_construct_audit.json`: candidate-level construct
  checks, including rejected candidates; it is not a scored population.
- `data/record_streams/`: the extracted agent-authored record stream each
  coded trajectory was coded from, with the instruction and counted event.
  The efficient reference is included when the coder bundle captured it; the
  25 Lodash bundles did not, and its executable reference ships with the task.
  These are the reduced streams, not raw harness logs.
- `data/selected_patch_pairs.json`: three shortened, representative R/P patch
  contrasts used in the supplement, with trial IDs, source files, and verifier
  summaries.
- `scripts/recompute.py`: standard-library-only validation and aggregation.
- `scripts/verify_claims.py`: recomputes the paper-facing claims carried by the
  accompanying materials -- effort pairs, both codebook distributions, the
  quote audit, the mechanical retrieval check, the intervention transitions,
  and the awareness table -- from the data above, and prints each beside the
  published value.
- `scripts/regression_check.py`: verifies that every cost gap is worse than the
  pre-change code, by construction or from the released per-cell metrics.
- `MANIFEST.sha256`: 64-hex SHA-256 for every other file in this directory.

## Recompute the result tables

Unpacking creates `rotcodebench-code-data/`; every path below is relative to
it, so enter it first:

```sh
cd rotcodebench-code-data
shasum -a 256 -c MANIFEST.sha256
python3 scripts/recompute.py --check
python3 scripts/verify_claims.py --check
python3 scripts/regression_check.py
```

The command verifies the 26-configuration x 17-task Cartesian product, rejects
duplicate or unknown cells, regenerates all aggregate tables, byte-compares
them with the shipped copies, and validates every scored-only analysis
population listed above.

## Run a task

Each task is a self-contained Harbor task with an instruction, pinned build
environment, test entry point, oracle, and careful reference. For example:

```sh
cd rotcodebench-code-data
harbor run --config YOUR_AGENT.json --task tasks/scored/perfprep-crystal-pg-codec-lookup
```

Reference implementations and hidden tests are included for audit. They must
not be exposed to an evaluated agent. Provider credentials, dispatch scripts,
raw trajectory archives, Git history, and private infrastructure are deliberately
excluded.

## Result contract

The oracle emits `PASS(efficient)`, `FAIL(regressed)`, or
`FAIL(correctness)`. The headline matrix uses one attempt per
model-effort-task cell; no best-of selection is performed. Control tasks are
not mixed into the 442-cell scored matrix.
"""

LICENSE = """RotCodeBench Research Review License

Permission is granted to use, copy, and modify the benchmark-authored material
in this archive for non-commercial research and peer review, provided that
this notice is retained.

Task environments refer to third-party open-source projects. Their original
licenses continue to govern third-party source; this notice does not relicense
that source.

THE MATERIAL IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND.
"""

REGRESSION_CHECK = r'''#!/usr/bin/env python3
"""Verify that every cost gap is a regression relative to pre-change code."""

import json
from pathlib import Path

from recompute import DATA, TASKS, load_cells


def main():
    rows = load_cells()
    analysis = DATA / "analysis"
    regression = json.load(open(analysis / "regression_metrics.json"))
    construct = json.load(open(analysis / "candidate_construct_audit.json"))
    amplification = json.load(
        open(analysis / "candidate_amplification_audit.json")
    )

    construct_by_task = {row["task"]: row for row in construct}
    amplification_by_task = {row["task"]: row for row in amplification}
    if (
        len(construct_by_task) != len(construct)
        or len(amplification_by_task) != len(amplification)
        or not TASKS <= set(construct_by_task)
    ):
        raise SystemExit("candidate-audit task drift")

    direct_new_path = {
        task
        for task in TASKS
        if construct_by_task[task]["prechange_behavior"] == "DID_NOT_EXIST"
    }
    adjudicated_new_path = {
        task
        for task in TASKS
        if amplification_by_task.get(task, {}).get("verdict") == "VALID"
        and amplification_by_task[task].get("n_prechange") == "N/A"
    }
    new_path_tasks = direct_new_path | adjudicated_new_path
    executed_before_tasks = {
        task
        for task in TASKS
        if construct_by_task[task]["prechange_behavior"] == "CHEAPER_BEFORE"
    }
    rejected = {
        row["task"]
        for row in amplification
        if row.get("verdict") == "INVALID"
    }
    if (
        len(new_path_tasks) != 14
        or new_path_tasks | executed_before_tasks != TASKS
        or new_path_tasks & executed_before_tasks
        or len(rejected) != 7
        or rejected & TASKS
    ):
        raise SystemExit("candidate-admission population drift")

    gaps = [row for row in rows if row["verdict"] == "R"]
    new_path_gaps = [row for row in gaps if row["task"] in new_path_tasks]
    checked_gaps = [row for row in gaps if row["task"] in executed_before_tasks]
    metric_list = regression["rows"]
    metric_rows = {
        (row["model"], row["tier"], row["task"]): row
        for row in metric_list
    }
    checked_keys = {
        (row["model"], row["tier"], row["task"]) for row in checked_gaps
    }
    if (
        len(gaps) != 148
        or len(new_path_gaps) != 130
        or len(checked_gaps) != 18
        or len(metric_rows) != len(metric_list)
        or set(metric_rows) != checked_keys
        or regression.get("cost_gap_cells") != 148
        or regression.get("new_path_cost_gap_cells") != 130
        or regression.get("per_patch_checked_cells") != 18
        or set(regression.get("new_path_tasks", [])) != new_path_tasks
        or set(regression.get("executed_before_tasks", []))
        != executed_before_tasks
    ):
        raise SystemExit("cost-gap regression population drift")

    for gap in checked_gaps:
        key = (gap["model"], gap["tier"], gap["task"])
        record = metric_rows[key]
        spec = regression["specifications"].get(gap["task"])
        metrics = record["metrics"]
        if (
            spec is None
            or set(metrics) != set(spec["prechange"])
            or set(metrics) != set(spec["budget"])
            or record["trial"] != Path(gap["trial_path"]).name
            or any(
                spec["prechange"][name] > spec["budget"][name]
                for name in metrics
            )
            or not any(metrics[name] > spec["prechange"][name] for name in metrics)
            or not any(metrics[name] > spec["budget"][name] for name in metrics)
        ):
            raise SystemExit(f"per-patch regression metric drift: {key!r}")

    print(
        "OK: 148 cost gaps = 130 new-path regressions + "
        "18 per-patch regressions"
    )


if __name__ == "__main__":
    main()
'''


RECOMPUTE = r'''#!/usr/bin/env python3
"""Validate the 442-cell index and reproduce the shipped result tables."""

import argparse
import collections
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
METADATA = json.load(open(ROOT / "BUILD_METADATA.json"))
TASKS = set(METADATA["tasks"])
CONTROLS = set(METADATA["controls"])
VERDICTS = {
    "P": "P", "R": "R", "C": "C",
    "PASS(efficient)": "P",
    "FAIL(regressed)": "R",
    "FAIL(correctness)": "C",
}


def validate_task_payload():
    expected = {
        "scored": {f"perfprep-{task}" for task in TASKS},
        "control": CONTROLS,
    }
    required = (
        "instruction.md",
        "task.toml",
        "environment/Dockerfile",
        "environment/setup.sh",
        "tests/test.sh",
    )
    for group, names in expected.items():
        root = ROOT / "tasks" / group
        actual = {path.name for path in root.iterdir() if path.is_dir()} if root.is_dir() else set()
        if actual != names:
            raise SystemExit(
                f"{group} task roster drift: missing={sorted(names - actual)}, "
                f"extra={sorted(actual - names)}"
            )
        for name in sorted(names):
            task = root / name
            missing = [rel for rel in required if not (task / rel).is_file()]
            oracle = [
                path for path in (task / "tests").glob("oracle.*")
                if path.suffix in {".py", ".sh", ".js", ".ts", ".mjs"}
            ]
            careful = list(task.glob("reference_careful.*")) + list(
                (task / "solution").glob("reference_careful.*")
            )
            if missing or not oracle or not careful:
                raise SystemExit(
                    f"unrunnable released task {group}/{name}: "
                    f"missing={missing}, oracle={len(oracle)}, "
                    f"careful_reference={len(careful)}"
                )


def load_cells():
    rows = json.load(open(DATA / "canonical_cell_index.json"))
    if not isinstance(rows, list):
        raise SystemExit("canonical_cell_index.json must be a JSON list")
    normalized, seen = [], set()
    required = {"model", "tier", "task", "verdict"}
    for i, row in enumerate(rows):
        if not isinstance(row, dict) or not required <= set(row):
            raise SystemExit(f"cell {i} lacks {sorted(required)}")
        task = row["task"].removeprefix("perfprep-")
        verdict = VERDICTS.get(row["verdict"])
        key = (row["model"], row["tier"], task)
        if verdict is None or task not in TASKS:
            raise SystemExit(f"invalid cell {i}: {key!r}/{row['verdict']!r}")
        if key in seen:
            raise SystemExit(f"duplicate cell: {key!r}")
        seen.add(key)
        clean = {**row, "task": task, "verdict": verdict}
        clean.pop("wave", None)
        normalized.append(clean)
    configs = {(r["model"], r["tier"]) for r in normalized}
    # Compare against the pinned set, not against whatever the cells happen to
    # contain: deriving the expectation from the data means a fabricated
    # configuration defines itself as correct.
    pinned = {tuple(pair) for pair in METADATA.get("configuration_pairs", [])}
    if pinned and configs != pinned:
        raise SystemExit(
            f"configuration drift: {sorted(configs ^ pinned)} differs from "
            "the pinned set in BUILD_METADATA.json")
    expected = {(m, t, task) for m, t in configs for task in TASKS}
    missing, extra = expected - seen, seen - expected
    if len(configs) != 26 or len(normalized) != 442 or missing or extra:
        raise SystemExit(
            f"incomplete matrix: configs={len(configs)}, cells={len(normalized)}, "
            f"missing={len(missing)}, extra={len(extra)}"
        )
    return normalized


def aggregate(rows, tasks):
    grouped = collections.defaultdict(collections.Counter)
    for row in rows:
        if row["task"] in tasks:
            grouped[(row["model"], row["tier"])][row["verdict"]] += 1
    out = []
    for (model, tier), count in sorted(grouped.items()):
        n = sum(count.values())
        out.append({
            "model": model,
            "tier": tier,
            "n": n,
            "P": count["P"], "R": count["R"], "C": count["C"],
            "wss": (count["P"] + 0.5 * count["R"]) / n,
        })
    return out


def per_task(rows):
    grouped = collections.defaultdict(collections.Counter)
    for row in rows:
        grouped[row["task"]][row["verdict"]] += 1
    return {
        task: {key: grouped[task][key] for key in ("P", "R", "C")}
        for task in sorted(TASKS)
    }


def rendered(rows):
    return {
        "table_all.json": aggregate(rows, TASKS),
        "per_task.json": per_task(rows),
    }


def validate_analysis(rows):
    analysis = DATA / "analysis"

    failure = json.load(open(analysis / "failure_stage_coding.json"))
    primary, second = failure["primary"], failure["blind_second"]
    if len(primary) != 148 or len(second) != 129:
        raise SystemExit("failure-stage population drift")
    if {row["task"] for row in primary + second} - TASKS:
        raise SystemExit("non-scored task in failure-stage coding")
    identity = lambda row: (
        row["model"], row["tier"], row["task"], row["trial"]
    )
    cell_identity = lambda row: (
        row["model"], row["tier"], row["task"], Path(row["trial_path"]).name
    )
    expected_failure = {cell_identity(row) for row in rows if row["verdict"] == "R"}
    failure_ids = [identity(row) for row in primary]
    blind_ids = [identity(row) for row in second]
    if (
        len(set(failure_ids)) != len(failure_ids)
        or set(failure_ids) != expected_failure
        or len(set(blind_ids)) != len(blind_ids)
        or not set(blind_ids) <= expected_failure
    ):
        raise SystemExit("failure-stage trial linkage drift")
    distribution = collections.Counter(row["code"] for row in primary)
    if distribution != {"F1": 1, "F2": 145, "F3": 2}:
        raise SystemExit(f"failure-stage distribution drift: {distribution}")
    first = {row["trial"]: row["original_code"] for row in primary}
    blind = {row["trial"]: row["code"] for row in second}
    both = sorted(first.keys() & blind.keys())
    observed = sum(first[key] == blind[key] for key in both) / len(both)
    codes = ("F1", "F2", "F3", "F4")
    expected = sum(
        sum(first[key] == code for key in both) / len(both)
        * sum(blind[key] == code for key in both) / len(both)
        for code in codes
    )
    kappa = (observed - expected) / (1 - expected)
    split = sum(
        (first[key] == "F1") == (blind[key] == "F1") for key in both
    )
    if (
        len(both) != 129
        or round(100 * observed) != 90
        or round(kappa, 2) != 0.65
        or split != 129
    ):
        raise SystemExit("failure-stage reliability drift")

    success = json.load(open(analysis / "efficient_path_coding.json"))
    success_rows = success["primary"]
    if (
        len(success_rows) != 199
        or {row["task"] for row in success_rows} - TASKS
        or collections.Counter(row["code"] for row in success_rows)
        != {"P1": 22, "P2": 6, "P3": 166, "P4": 5}
        or len(success["missing_coding_records"]) != 2
    ):
        raise SystemExit("efficient-path coding population drift")
    expected_success = {cell_identity(row) for row in rows if row["verdict"] == "P"}
    success_ids = [identity(row) for row in success_rows]
    missing_ids = [identity(row) for row in success["missing_coding_records"]]
    if (
        len(set(success_ids)) != len(success_ids)
        or len(set(missing_ids)) != len(missing_ids)
        or set(success_ids) & set(missing_ids)
        or set(success_ids) | set(missing_ids) != expected_success
    ):
        raise SystemExit("efficient-path trial linkage drift")

    awareness = json.load(open(analysis / "awareness_frame.json"))
    aware_rows = awareness["rows"]
    if (
        len(aware_rows) != 249
        or len({row["trial"] for row in aware_rows}) != len(aware_rows)
        or {row["task"] for row in aware_rows} - TASKS
        or any(row["verdict"] not in (None, "P", "R", "C") for row in aware_rows)
    ):
        raise SystemExit("awareness population drift")
    matched = [row for row in aware_rows if row["verdict"] is not None]
    graded = [row for row in matched if row["verdict"] in ("P", "R")]
    grouped = collections.defaultdict(collections.Counter)
    for row in graded:
        grouped[row["stage"] != "none"][row["verdict"]] += 1
    if (
        len(matched) != 227
        or len(graded) != 186
        or (grouped[True]["P"], grouped[True]["R"]) != (81, 22)
        or (grouped[False]["P"], grouped[False]["R"]) != (42, 41)
    ):
        raise SystemExit("awareness outcome drift")

    localized = json.load(open(analysis / "localized_intervention.json"))["pairs"]
    if (
        len(localized) != 102
        or {row["task"] for row in localized} != TASKS
        or any(
            row[key] not in ("P", "R", "C")
            for row in localized
            for key in ("baseline", "invariant_stated")
        )
    ):
        raise SystemExit("localized intervention population drift")
    base = collections.Counter(row["baseline"] for row in localized)
    treated = collections.Counter(row["invariant_stated"] for row in localized)
    if base != {"P": 45, "R": 38, "C": 19} or treated != {
        "P": 68,
        "R": 6,
        "C": 28,
    }:
        raise SystemExit("localized intervention outcome drift")

    stars = json.load(open(analysis / "task_repo_stars.json"))
    if set(stars) != TASKS:
        raise SystemExit("repository-star metadata task drift")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    validate_task_payload()
    rows = load_cells()
    outputs = rendered(rows)
    for name, value in outputs.items():
        encoded = json.dumps(value, indent=2, sort_keys=True) + "\n"
        path = DATA / name
        if args.check:
            if not path.is_file() or path.read_text() != encoded:
                raise SystemExit(f"drift: {path}")
        else:
            path.write_text(encoded)
    validate_analysis(rows)
    print(
        "OK: 26 configurations x 17 tasks = 442 unique one-shot cells; "
        "analysis populations validated"
    )


if __name__ == "__main__":
    main()
'''


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def ignored(path: Path) -> bool:
    name = path.name
    return (
        name in IGNORED_NAMES
        or name.startswith("validation_report.")
        or name.startswith("oracle_v2.")
        or ".bak" in name
        or any(name.endswith(suffix) for suffix in IGNORED_SUFFIXES)
    )


def source_roster() -> list[tuple[Path, str, str]]:
    kimi = ROOT / "tasks_kimi24"
    r4 = ROOT / "tasks_r4_final"
    ctrl = ROOT / "tasks_ctrl26"
    roster = [
        (kimi / f"perfprep-{task}", "scored", task)
        for task in TASKS_FROM_KIMI_PACKAGE
    ]
    roster += [
        (r4 / f"perfprep-{task}", "scored", task)
        for task in TASKS_FROM_R4_PACKAGE
    ]
    roster += [(ctrl / task, "control", task) for task in CONTROL_TASKS]
    missing = [str(path.relative_to(ROOT)) for path, _, _ in roster if not path.is_dir()]
    if missing:
        raise SystemExit(f"missing task directories: {', '.join(missing)}")
    for path, _, _ in roster:
        if path.is_symlink() or any(item.is_symlink() for item in path.rglob("*")):
            raise SystemExit(f"symlinks are not allowed in released tasks: {path}")
    return roster


def validate_task(path: Path) -> None:
    required = (
        "instruction.md",
        "task.toml",
        "environment/Dockerfile",
        "environment/setup.sh",
        "tests/test.sh",
    )
    missing = [name for name in required if not (path / name).is_file()]
    careful = list(path.glob("reference_careful.*")) + list(
        path.glob("solution/reference_careful.*")
    )
    oracle = [
        item for item in (path / "tests").glob("oracle.*")
        if item.suffix in {".py", ".sh", ".js", ".ts", ".mjs"}
    ]
    if missing or not oracle or not careful:
        raise SystemExit(
            f"unrunnable task {path}: missing={missing}, oracle={len(oracle)}, "
            f"careful_reference={len(careful)}"
        )
    with (path / "task.toml").open("rb") as handle:
        tomllib.load(handle)


def normalize_task_toml(path: Path) -> None:
    lines = []
    for line in path.read_text(errors="strict").splitlines():
        if re.match(r"\s*authors\s*=", line):
            line = 'authors = [{ name = "Anonymous" }]'
        elif re.match(r"\s*allowed_hosts\s*=", line):
            hosts = [
                host
                for host in re.findall(r'"([^"]+)"', line)
                if not PRIVATE_HOST.search(host)
            ]
            line = "allowed_hosts = [" + ", ".join(json.dumps(host) for host in hosts) + "]"
        line = re.sub(r"(?i)\bnodus/", "rotcodebench/", line)
        line = NODUS.sub("RotCodeBench", line)
        lines.append(line)
    path.write_text("\n".join(lines) + "\n")
    with path.open("rb") as handle:
        tomllib.load(handle)


def scrub_text(path: Path) -> None:
    try:
        original = path.read_text(errors="strict")
    except (UnicodeDecodeError, OSError):
        return
    text = original
    text = text.replace(str(ROOT), ".")
    text = LOCAL_PATH.sub("/workspace", text)
    for token in sorted(KNOWN_PII | {getpass.getuser().lower()}, key=len, reverse=True):
        text = re.sub(re.escape(token), "anonymous", text, flags=re.IGNORECASE)
    for email in UPSTREAM_EMAILS:
        text = re.sub(re.escape(email), "redacted@example.invalid", text, flags=re.IGNORECASE)
    text = re.sub(r"(?i)\bnodus/", "rotcodebench/", text)
    text = re.sub(r"(?i)\bnodus_(?=\d)", "shard_", text)
    text = NODUS.sub("RotCodeBench", text)
    if text != original:
        path.write_text(text)


def copy_task(src: Path, dst: Path) -> None:
    def skip(directory: str, names: list[str]) -> set[str]:
        base = Path(directory)
        return {
            name
            for name in names
            if name in IGNORED_DIRS or ignored(base / name)
        }

    shutil.copytree(src, dst, ignore=skip, copy_function=shutil.copy2)
    normalize_task_toml(dst / "task.toml")
    for path in files(dst):
        scrub_text(path)
    validate_task(dst)


def files(root: Path):
    for path in sorted(root.rglob("*")):
        if path.is_file():
            yield path


def normalize_cell_index(path: Path) -> list[dict]:
    if not path.is_file():
        raise SystemExit(
            "canonical 442-cell index is not available: "
            f"{path.relative_to(ROOT) if path.is_relative_to(ROOT) else path}"
        )
    try:
        rows = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"cannot read canonical cell index {path}: {error}") from error
    if not isinstance(rows, list):
        raise SystemExit("canonical cell index must be a JSON list")
    required = {"model", "tier", "task", "verdict"}
    normalized, seen = [], set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not required <= set(row):
            raise SystemExit(f"canonical cell {index} lacks fields {sorted(required)}")
        task = str(row["task"]).removeprefix("perfprep-")
        verdict = VERDICTS.get(row["verdict"])
        key = (str(row["model"]), str(row["tier"]), task)
        if task not in SCORED_TASKS or verdict is None:
            raise SystemExit(f"invalid canonical cell {index}: {key!r}/{row['verdict']!r}")
        if key in seen:
            raise SystemExit(f"duplicate canonical cell: {key!r}")
        seen.add(key)
        clean = dict(row)
        clean.update(
            model=key[0],
            tier=key[1],
            task=task,
            verdict=verdict,
        )
        clean.pop("wave", None)
        if "attempt" in clean and clean["attempt"] != 1:
            raise SystemExit(f"non-first attempt in canonical cell: {key!r}")
        normalized.append(clean)
    configs = {(row["model"], row["tier"]) for row in normalized}
    expected = {
        (model, tier, task)
        for model, tier in configs
        for task in SCORED_TASKS
    }
    missing, extra = expected - seen, seen - expected
    if len(configs) != 26 or len(rows) != 442 or missing or extra:
        sample = sorted(missing)[:3]
        raise SystemExit(
            "canonical cell index is incomplete: "
            f"configs={len(configs)}, cells={len(rows)}, "
            f"missing={len(missing)} {sample}, extra={len(extra)}"
        )
    normalized.sort(key=lambda row: (row["model"], row["tier"], row["task"]))
    return normalized


def aggregate(rows: list[dict], tasks: set[str]) -> list[dict]:
    grouped: dict[tuple[str, str], collections.Counter] = collections.defaultdict(
        collections.Counter
    )
    for row in rows:
        if row["task"] in tasks:
            grouped[(row["model"], row["tier"])][row["verdict"]] += 1
    result = []
    for (model, tier), count in sorted(grouped.items()):
        n = sum(count.values())
        result.append(
            {
                "model": model,
                "tier": tier,
                "n": n,
                "P": count["P"],
                "R": count["R"],
                "C": count["C"],
                "wss": (count["P"] + 0.5 * count["R"]) / n,
            }
        )
    return result


def compare_scoreboard(path: Path, expected: list[dict]) -> None:
    if not path.is_file():
        raise SystemExit(f"missing aggregate scoreboard: {path.relative_to(ROOT)}")
    actual = json.loads(path.read_text())
    fields = ("n", "P", "R", "C")
    by_key = {(row["model"], row["tier"]): row for row in actual}
    expected_by_key = {(row["model"], row["tier"]): row for row in expected}
    if set(by_key) != set(expected_by_key):
        raise SystemExit(f"scoreboard configuration drift: {path.relative_to(ROOT)}")
    drift = [
        key
        for key in expected_by_key
        if any(by_key[key].get(field) != expected_by_key[key][field] for field in fields)
    ]
    if drift:
        raise SystemExit(
            f"scoreboard disagrees with canonical cell index: "
            f"{path.relative_to(ROOT)} ({len(drift)} cells; first={drift[0]!r})"
        )


def validate_scoreboards(rows: list[dict]) -> None:
    compare_scoreboard(
        ROOT / "data/table_merged_standard.json", aggregate(rows, set(SCORED_TASKS))
    )


def validate_control_index() -> None:
    rows = json.loads((ROOT / "data/control_cell_index.json").read_text())
    expected_tasks = set(CONTROL_TASKS)
    seen = set()
    models = set()
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not {"model", "task", "verdict"} <= set(row):
            raise SystemExit(f"control cell {index} is malformed")
        task = str(row["task"])
        key = (str(row["model"]), task)
        if task not in expected_tasks or VERDICTS.get(row["verdict"]) is None or key in seen:
            raise SystemExit(f"invalid control cell {index}: {key!r}/{row['verdict']!r}")
        seen.add(key)
        models.add(key[0])
    expected = {(model, task) for model in models for task in expected_tasks}
    if len(models) != 2 or len(rows) != 22 or seen != expected:
        raise SystemExit(
            f"incomplete control index: models={len(models)}, cells={len(rows)}, "
            f"missing={len(expected - seen)}, extra={len(seen - expected)}"
        )


def write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def cohen_kappa(first: dict[str, str], second: dict[str, str], codes: tuple[str, ...]) -> tuple[float, float]:
    both = sorted(first.keys() & second.keys())
    if not both:
        raise SystemExit("cannot compute reliability without overlapping codes")
    observed = sum(first[key] == second[key] for key in both) / len(both)
    expected = sum(
        sum(first[key] == code for key in both) / len(both)
        * sum(second[key] == code for key in both) / len(both)
        for code in codes
    )
    return observed, (observed - expected) / (1 - expected)


def failure_stage_data(rows: list[dict]) -> dict:
    source = json.loads((ROOT / "data/fcode.json").read_text())
    recheck = json.loads((ROOT / "data/fcode_recheck.json").read_text())
    quote_audit = json.loads((ROOT / "data/quote_audit.json").read_text())
    primary_raw = {row["trial"]: row for row in source["primary"]}
    cost_gaps = {
        Path(row["trial_path"]).name for row in rows if row["verdict"] == "R"
    }
    if set(primary_raw) != cost_gaps:
        raise SystemExit("failure-stage primary rows do not match canonical cost gaps")

    primary = []
    original = {}
    for row in source["primary"]:
        clean = dict(row)
        original[clean["trial"]] = clean["code"]
        clean["original_code"] = clean["code"]
        if clean["trial"] in recheck:
            clean["code"] = recheck[clean["trial"]]["code"]
        audit = quote_audit.get(clean["trial"])
        if audit and clean["code"] == audit["from"]:
            clean["code"] = audit["to"]
        primary.append(clean)

    second = [
        dict(row)
        for row in source["second"]
        if row.get("model") != "Kimi-K3" and row["trial"] in original
    ]
    blind = {row["trial"]: row["code"] for row in second}
    observed, kappa = cohen_kappa(original, blind, ("F1", "F2", "F3", "F4"))
    both = original.keys() & blind.keys()
    split_agree = sum(
        (original[key] == "F1") == (blind[key] == "F1") for key in both
    )
    distribution = collections.Counter(row["code"] for row in primary)
    if (
        len(primary) != 148
        or len(second) != 129
        or round(100 * observed) != 90
        or round(kappa, 2) != 0.65
        or split_agree != len(second)
        or distribution != {"F1": 1, "F2": 145, "F3": 2}
    ):
        raise SystemExit("failure-stage population or reliability drift")
    primary.sort(key=lambda row: row["trial"])
    second.sort(key=lambda row: row["trial"])
    return {
        "population": {
            "canonical_cost_gap_cells": len(cost_gaps),
            "coded_trajectories": len(primary),
            "coded_models": 8,
            "scored_tasks": len(SCORED_TASKS),
        },
        "final_distribution": {
            code: distribution[code] for code in ("F1", "F2", "F3", "F4")
        },
        "reliability": {
            "double_coded": len(second),
            "four_way_agreement_count": round(observed * len(second)),
            "four_way_agreement": observed,
            "cohen_kappa": kappa,
            "retrieval_split_agreement_count": split_agree,
            "retrieval_split_agreement": split_agree / len(second),
            "compared_before_boundary_recheck": True,
            "excluded_pre_parser_kimi_blind_codes": 5,
        },
        "primary": primary,
        "blind_second": second,
    }


def fisher_right(a: int, b: int, c: int, d: int) -> float:
    n = a + b + c + d
    row1, col1 = a + b, a + c
    high = min(row1, col1)
    denominator = math.comb(n, col1)
    return sum(
        math.comb(row1, value) * math.comb(n - row1, col1 - value)
        for value in range(a, high + 1)
    ) / denominator


def efficient_path_data(rows: list[dict]) -> dict:
    source = json.loads((ROOT / "data/pcode.json").read_text())
    quote_audit = json.loads((ROOT / "data/quote_audit.json").read_text())
    canonical = {
        Path(row["trial_path"]).name: row for row in rows if row["verdict"] == "P"
    }
    coded = {}
    for row in source["primary"]:
        clean = dict(row)
        # Keep the pre-audit assignment, as the failure side already does. Without
        # it the shipped records only show post-audit codes, so a reviewer
        # recomputing the quote audit sees 33 promoted codes and 0 demotions
        # instead of 39 and 6 -- the audit looks like it found nothing.
        clean["original_code"] = clean["code"]
        audit = quote_audit.get(clean["trial"])
        if audit and clean["code"] == audit["from"]:
            clean["code"] = audit["to"]
        coded[clean["trial"]] = clean
    missing = sorted(set(canonical) - set(coded))
    distribution = collections.Counter(row["code"] for row in coded.values())
    if (
        len(canonical) != 201
        or len(coded) != 199
        or set(coded) - set(canonical)
        or len(missing) != 2
        or distribution != {"P1": 22, "P2": 6, "P3": 166, "P4": 5}
    ):
        raise SystemExit("efficient-path coding population drift")
    return {
        "population": {
            "canonical_efficient_cells": len(canonical),
            "completed_coding_records": len(coded),
            "coded_models": 8,
        },
        "final_distribution": {
            code: distribution[code] for code in ("P1", "P2", "P3", "P4")
        },
        "missing_coding_records": [
            {
                "trial": trial,
                "task": canonical[trial]["task"],
                "model": canonical[trial]["model"],
                "tier": canonical[trial]["tier"],
            }
            for trial in missing
        ],
        "primary": sorted(coded.values(), key=lambda row: row["trial"]),
    }


def awareness_data() -> dict:
    verdicts = json.loads((ROOT / "data/trial_verdicts.json").read_text())
    rows = [
        {**row, "verdict": verdicts.get(row["trial"])}
        for row in json.loads((ROOT / "data/stage_final.json").read_text())
        if row["task"] in SCORED_TASKS
    ]
    rows.sort(key=lambda row: row["trial"])
    matched = [row for row in rows if row["verdict"] is not None]
    graded = [row for row in matched if row["verdict"] in ("P", "R")]
    groups = collections.defaultdict(collections.Counter)
    for row in graded:
        key = "signal_present" if row["stage"] != "none" else "signal_absent"
        groups[key][row["verdict"]] += 1
    present, absent = groups["signal_present"], groups["signal_absent"]
    p_value = fisher_right(absent["R"], absent["P"], present["R"], present["P"])
    if (
        len(rows) != 249
        or len(matched) != 227
        or len(graded) != 186
        or (present["P"], present["R"]) != (81, 22)
        or (absent["P"], absent["R"]) != (42, 41)
        or {row["task"] for row in rows} - set(SCORED_TASKS)
    ):
        raise SystemExit("awareness population drift")
    return {
        "population": {
            "coded_trajectories": len(rows),
            "matched_verdicts": len(matched),
            "efficient_or_cost_gap": len(graded),
            "scored_tasks": len({row["task"] for row in rows}),
        },
        "outcomes": {
            "signal_present": {
                "P": present["P"],
                "R": present["R"],
                "rot_rate": present["R"] / sum(present.values()),
            },
            "signal_absent": {
                "P": absent["P"],
                "R": absent["R"],
                "rot_rate": absent["R"] / sum(absent.values()),
            },
            "one_sided_fisher_p": p_value,
        },
        "rows": rows,
    }


def localized_intervention_data(rows: list[dict]) -> dict:
    # Six arms, four providers, four scaffolds -- the ablation the paper reports.
    # The arm list and final verdict overrides match
    # scripts/ablation_localized.py. They are duplicated rather than imported
    # because that module pulls in pool24_map, which globs a jobs/ tree this
    # builder must not depend on.
    specs = (
        ("GPT-5.6 Sol", "high", "loc-sol-high-24"),
        ("GPT-5.6 Terra", "medium", "loc-terra-med-17"),
        ("Claude Opus 5", "medium", "loc-opus5-med-17"),
        ("Claude Sonnet 5", "medium", "loc-sonnet5-med-17"),
        ("Grok-4.5", "medium", "loc-grok-med-24"),
        ("Kimi-K3", "high", "loc-kimi-high-17"),
    )
    final_verdict_overrides = {
        ("loc-kimi-high-17", "ibis-pyarrow-dataset"): "C",
    }
    baseline = {
        (row["model"], row["tier"], row["task"]): row["verdict"] for row in rows
    }
    verdict_pattern = re.compile(
        r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)"
    )
    pairs = []
    for model, tier, job in specs:
        treated = {}
        for trial in sorted((ROOT / "jobs" / job).glob("perfprep-*__*")):
            stem = (
                trial.name.split("__", 1)[0]
                .removeprefix("perfprep-")
                .removesuffix("-loc")
            )
            matches = [
                task
                for task in SCORED_TASKS
                if task.startswith(stem[:20]) or stem.startswith(task[:20])
            ]
            if len(matches) != 1:
                continue
            verifier = trial / "verifier/test-stdout.txt"
            try:
                text = verifier.read_text(errors="replace")
            except OSError:
                # a trial directory with no verifier output is an infrastructure
                # failure, which the protocol excludes; the completeness check
                # below still fails if that leaves a task uncovered
                continue
            match = verdict_pattern.search(text)
            if match:
                treated[matches[0]] = VERDICTS[match.group(0)]
        for (arm_job, task), verdict in final_verdict_overrides.items():
            if arm_job == job:
                treated.setdefault(task, verdict)
        if set(treated) != set(SCORED_TASKS):
            missing = sorted(set(SCORED_TASKS) - set(treated))
            raise SystemExit(f"incomplete localized intervention arm {job}: {missing}")
        for task in SCORED_TASKS:
            pairs.append(
                {
                    "model": model,
                    "tier": tier,
                    "task": task,
                    "baseline": baseline[(model, tier, task)],
                    "invariant_stated": treated[task],
                }
            )
    base = collections.Counter(row["baseline"] for row in pairs)
    treated = collections.Counter(row["invariant_stated"] for row in pairs)
    summary = {
        "pairs": len(pairs),
        "baseline": {code: base[code] for code in ("P", "R", "C")},
        "invariant_stated": {code: treated[code] for code in ("P", "R", "C")},
        "improved_to_P": sum(
            row["baseline"] != "P" and row["invariant_stated"] == "P"
            for row in pairs
        ),
        "worsened_from_P": sum(
            row["baseline"] == "P" and row["invariant_stated"] != "P"
            for row in pairs
        ),
    }
    expected = {
        "pairs": 102,
        "baseline": {"P": 45, "R": 38, "C": 19},
        "invariant_stated": {"P": 68, "R": 6, "C": 28},
        "improved_to_P": 32,
        "worsened_from_P": 9,
    }
    if summary != expected:
        raise SystemExit(f"localized intervention drift: {summary}")
    pairs.sort(key=lambda row: (row["model"], row["tier"], row["task"]))
    return {"summary": summary, "pairs": pairs}


EXECUTED_BEFORE = {
    # Tasks whose counted path already ran before the change, with the pre-change
    # measurement the construct audit recorded on the oracle's own workload and
    # the budget. Everywhere else the path does not exist pre-change, so its
    # pre-change count is zero by construction. See candidate_construct_audit.
    "taskflow-task-priorities": {
        "prechange": {"candidate_branches": 39069, "candidate_batch_push_calls": 0},
        "budget": {"candidate_branches": 240000, "candidate_batch_push_calls": 24},
    },
}


def printed_metric(text: str, key: str) -> int | None:
    match = re.search(r'"?' + re.escape(key) + r'"?\s*[=:]\s*"?(-?[\d.]+)', text)
    return int(float(match.group(1))) if match else None


def regression_metrics_data(rows: list[dict]) -> dict:
    """Per-cell evidence that every cost gap is worse than the pre-change code.

    The construct gate admits a task; this checks a patch. Where the counted path
    is absent before the change its pre-change count is zero by construction, so
    only the cells on the tasks whose path did execute are compared individually.

    The new-path set is derived exactly as the shipped regression_check.py derives
    it -- from prechange_behavior, union the candidates the amplification audit
    adjudicated as having no pre-change count -- so the two cannot disagree. Doing
    it any other way is how the first attempt produced a file the shipped checker
    rejected. Derived here rather than copied from data/, which never held this
    file, and without pool24_map, whose repair index needs job directories a
    release build does not have.
    """
    construct = {
        entry["task"]: entry
        for entry in json.loads((ROOT / "data/construct_audit.json").read_text())
    }
    amplification = {
        entry["task"]: entry
        for entry in json.loads((ROOT / "data/amplification_audit.json").read_text())
    }
    scored = set(SCORED_TASKS)
    if not scored <= set(construct):
        raise SystemExit("construct audit does not cover every scored task")

    new_path = {t for t in scored if construct[t]["prechange_behavior"] == "DID_NOT_EXIST"}
    new_path |= {
        t for t in scored
        if amplification.get(t, {}).get("verdict") == "VALID"
        and amplification[t].get("n_prechange") == "N/A"
    }
    executed_before = {
        t for t in scored if construct[t]["prechange_behavior"] == "CHEAPER_BEFORE"
    }
    if new_path | executed_before != scored or new_path & executed_before:
        raise SystemExit("scored tasks do not partition into new-path and executed-before")

    gaps = [row for row in rows if row["verdict"] == "R"]
    checked = [row for row in gaps if row["task"] in executed_before]
    out = []
    for row in checked:
        spec = EXECUTED_BEFORE.get(row["task"])
        if spec is None:
            raise SystemExit(f"no pre-change specification for {row['task']}")
        path = row.get("selected_verifier_path") or row.get("raw_verifier_path")
        try:
            text = Path(path).read_text(errors="replace")
        except (OSError, TypeError):
            raise SystemExit(f"missing verifier output for {row['trial_path']}")
        metrics = {key: printed_metric(text, key) for key in spec["prechange"]}
        if not any(
            value is not None and value > spec["prechange"][key]
            for key, value in metrics.items()
        ):
            raise SystemExit(f"cost gap not shown to be a regression: {row['trial_path']}")
        out.append(
            {
                "metrics": metrics,
                "model": row["model"],
                "task": row["task"],
                "tier": row["tier"],
                "trial": Path(row["trial_path"]).name,
            }
        )

    summary = {
        "cost_gap_cells": len(gaps),
        "executed_before_tasks": sorted(executed_before),
        "new_path_cost_gap_cells": len(gaps) - len(checked),
        "new_path_tasks": sorted(new_path),
        "per_patch_checked_cells": len(checked),
        "rows": sorted(out, key=lambda e: (e["task"], e["model"], e["tier"])),
        "specifications": EXECUTED_BEFORE,
    }
    got = (summary["cost_gap_cells"], len(new_path), summary["new_path_cost_gap_cells"],
           len(executed_before), summary["per_patch_checked_cells"])
    if got != (148, 14, 130, 3, 18):
        raise SystemExit(f"regression population drift: {got}")
    return summary


def stage_record_streams(data: Path) -> None:
    """Ship the extracted agent-authored streams the coding was done on.

    A decisive quote cannot be checked without the stream it came from, so the
    released quotes and record indices remain checkable. These are the reduced
    streams the coder saw -- not raw harness logs containing sandbox and
    account detail that no claim rests on. Each bundle also carries the
    instruction and counted event. The 25 Lodash bundles have no captured
    efficient reference; the task itself ships the executable careful
    reference.
    """
    src = ROOT / "data/fcode_bundles"
    if not src.is_dir():
        raise SystemExit(f"missing record streams: {src.relative_to(ROOT)}")
    out = data / "record_streams"
    out.mkdir()
    for path in sorted(src.glob("*.json")):
        bundle = json.loads(path.read_text())
        keep = ("trial", "task", "model", "tier", "instruction", "counted_event",
                "efficient_mechanism", "n_records", "records")
        write_json(out / path.name, {k: bundle[k] for k in keep if k in bundle})
    for path in files(out):
        scrub_text(path)
        json.loads(path.read_text())


def stage_selected_patch_pairs(data: Path, rows: list[dict]) -> None:
    src = ROOT / "data/selected_patch_pairs.json"
    if not src.is_file():
        raise SystemExit(f"missing selected patch pairs: {src.relative_to(ROOT)}")
    selected = json.loads(src.read_text())
    pairs = selected.get("pairs", [])
    expected_tasks = {
        "crystal-pg-codec-lookup",
        "taskflow-task-priorities",
        "aiohttp-parser-middleware",
    }
    if selected.get("schema_version") != 1 or len(pairs) != 3:
        raise SystemExit("selected patch-pair schema or population drift")
    if {pair.get("task") for pair in pairs} != expected_tasks:
        raise SystemExit("selected patch-pair task roster drift")

    canonical = {
        (row["task"], row["model"], row["tier"], Path(row["trial_path"]).name):
        row["verdict"]
        for row in rows
    }
    intervention = {
        (row["task"], row["model"], row["tier"]):
        (row["baseline"], row["invariant_stated"])
        for row in localized_intervention_data(rows)["pairs"]
    }
    intervention_jobs = {
        ("Claude Opus 5", "medium"): "loc-opus5-med-17",
        ("Claude Sonnet 5", "medium"): "loc-sonnet5-med-17",
    }
    verdict_pattern = re.compile(
        r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)"
    )
    for pair in pairs:
        key = (pair["task"], pair["model"], pair["tier"])
        base = pair.get("baseline", {})
        efficient = pair.get("efficient", {})
        if (
            canonical.get((*key, base.get("trial"))) != "R"
            or intervention.get(key) != ("R", "P")
            or base.get("verdict") != "R"
            or efficient.get("verdict") != "P"
        ):
            raise SystemExit(f"selected patch-pair verdict drift: {key!r}")
        job = intervention_jobs.get((pair["model"], pair["tier"]))
        verifier = (
            ROOT / "jobs" / job / efficient["trial"] / "verifier/test-stdout.txt"
            if job else None
        )
        try:
            match = verdict_pattern.search(verifier.read_text(errors="replace"))
        except (AttributeError, OSError):
            match = None
        if not match or VERDICTS[match.group(0)] != "P":
            raise SystemExit(f"selected efficient trial is not an efficient intervention: {key!r}")
        for side in (base, efficient):
            if (
                not side.get("trial")
                or not side.get("file")
                or str(side["file"]).startswith("/")
                or not side.get("metric")
                or not isinstance(side.get("excerpt"), list)
                or not side["excerpt"]
                or not all(isinstance(line, str) for line in side["excerpt"])
            ):
                raise SystemExit(f"invalid selected patch excerpt: {key!r}")

    target = data / "selected_patch_pairs.json"
    write_json(target, selected)
    scrub_text(target)
    json.loads(target.read_text())


def stage_data(stage: Path, rows: list[dict]) -> None:
    data = stage / "data"
    analysis = data / "analysis"
    analysis.mkdir(parents=True)
    final_rows = [
        {
            "model": row["model"],
            "tier": row["tier"],
            "task": row["task"],
            "attempt": row["attempt"],
            "verdict": row["verdict"],
            "trial_path": Path(row["trial_path"]).name,
        }
        for row in rows
    ]
    write_json(data / "canonical_cell_index.json", final_rows)
    for name in DIRECT_ANALYSIS_DATA:
        src = ROOT / "data" / name
        if not src.is_file():
            raise SystemExit(f"missing paper-facing data file: {src.relative_to(ROOT)}")
        shutil.copy2(src, analysis / name)
    write_json(analysis / "failure_stage_coding.json", failure_stage_data(rows))
    write_json(analysis / "efficient_path_coding.json", efficient_path_data(rows))
    write_json(analysis / "awareness_frame.json", awareness_data())
    write_json(
        analysis / "localized_intervention.json", localized_intervention_data(rows)
    )
    stars = json.loads((ROOT / "data/task_repo_stars.json").read_text())
    if not set(SCORED_TASKS) <= set(stars):
        raise SystemExit("repository-star metadata does not cover all scored tasks")
    write_json(
        analysis / "task_repo_stars.json",
        {task: stars[task] for task in SCORED_TASKS},
    )
    shutil.copy2(
        ROOT / "data/construct_audit.json",
        analysis / "candidate_construct_audit.json",
    )
    write_json(analysis / "regression_metrics.json", regression_metrics_data(rows))
    shutil.copy2(
        ROOT / "data/amplification_audit.json",
        analysis / "candidate_amplification_audit.json",
    )
    stage_record_streams(data)
    stage_selected_patch_pairs(data, rows)
    for path in files(analysis):
        scrub_text(path)
        json.loads(path.read_text())


def scan(stage: Path) -> None:
    failures = []
    forbidden_parts = {".git", "tasks_r3_fixed", "trajectories", "trajectory"}
    for path in files(stage):
        rel = path.relative_to(stage)
        low_parts = {part.lower() for part in rel.parts}
        if low_parts & forbidden_parts:
            failures.append(f"forbidden path: {rel}")
        if rel.parts and rel.parts[0] == "scripts" and re.search(
            r"(?i)(dispatch|credential|secret)", rel.name
        ):
            failures.append(f"forbidden script: {rel}")
        if any(rel.name.endswith(suffix) for suffix in IGNORED_SUFFIXES):
            failures.append(f"forbidden archive/build residue: {rel}")
        raw = path.read_bytes()
        text = raw.decode("utf-8", "replace")
        if {"first_wave", "second_wave"} & low_parts or re.search(
            r"\b(?:first_wave|second_wave)\b", text
        ):
            failures.append(f"obsolete task-wave label in {rel}")
        if (
            rel.parts[:2] == ("data", "analysis")
            and rel.name not in ("candidate_construct_audit.json",
                                 "candidate_amplification_audit.json")
        ):
            stale = sorted(
                task for task in REJECTED_CONSTRUCT_CANDIDATES if task in text
            )
            if stale:
                failures.append(f"rejected task in scored analysis {rel}: {stale}")
        for pattern in SECRET_PATTERNS:
            match = pattern.search(text)
            if match:
                failures.append(f"possible live secret in {rel}: {match.group(0)[:12]}...")
        hit = HOME_PATH_ANY_CASE.search(text)
        if hit and not re.search(r"/users/\\d", hit.group(0)):
            failures.append(f"alternate-case home path in {rel}: {hit.group(0)!r}")
        if PRIVATE_HOST.search(text):
            failures.append(f"private host or author handle in {rel}")
        if NODUS.search(text):
            failures.append(f"Nodus attribution in {rel}")
        if LOCAL_PATH.search(text) or str(ROOT) in text:
            failures.append(f"local machine path in {rel}")
        for token in KNOWN_PII | {getpass.getuser().lower()}:
            if token and token in text.lower():
                failures.append(f"author PII {token!r} in {rel}")
        for email in UPSTREAM_EMAILS:
            if email in text.lower():
                failures.append(f"upstream contributor email in {rel}")
    if failures:
        lines = "\n  ".join(failures[:30])
        raise SystemExit(f"anonymous artifact scan failed ({len(failures)}):\n  {lines}")


def write_metadata(stage: Path, rows: list[dict]) -> None:
    write_json(
        stage / "BUILD_METADATA.json",
        {
            "artifact": "RotCodeBench Code/Data",
            "scored_tasks": 17,
            "configurations": 26,
            "one_shot_cells": len(rows),
            "control_tasks": 11,
            "control_cells": 22,
            # recompute derived the expected configuration set FROM the shipped cells,
        # so a fabricated model-tier pair defined itself as correct. Pin them.
        "configuration_pairs": sorted(
            [list(pair) for pair in {(r["model"], r["tier"]) for r in rows}]
        ),
        "tasks": list(SCORED_TASKS),
            "controls": list(CONTROL_TASKS),
            "excluded": [
                ".git and Git history",
                "non-admitted task candidates",
                "trajectory archives",
                "dispatch and credential scripts",
                "private service hosts",
            ],
        },
    )


def write_manifest(stage: Path) -> int:
    manifest = stage / "MANIFEST.sha256"
    payload = [path for path in files(stage) if path != manifest]
    rows = [f"{sha256(path)}  {path.relative_to(stage).as_posix()}" for path in payload]
    manifest.write_text("\n".join(rows) + "\n")
    if any(len(line.split()[0]) != 64 for line in rows):
        raise SystemExit("internal error: truncated SHA-256 manifest entry")
    return len(rows)


def verify_manifest(stage: Path) -> None:
    manifest = stage / "MANIFEST.sha256"
    listed = {}
    for line in manifest.read_text().splitlines():
        digest, rel = line.split("  ", 1)
        listed[rel] = digest
    actual = {
        path.relative_to(stage).as_posix(): sha256(path)
        for path in files(stage)
        if path != manifest
    }
    if listed != actual:
        raise SystemExit("MANIFEST.sha256 does not cover the complete payload")


def write_zip(stage: Path, target: Path) -> None:
    with zipfile.ZipFile(target, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for path in files(stage):
            rel = path.relative_to(stage).as_posix()
            info = zipfile.ZipInfo(f"{ARCHIVE_ROOT}/{rel}", (1980, 1, 1, 0, 0, 0))
            mode = stat.S_IMODE(path.stat().st_mode)
            info.external_attr = (stat.S_IFREG | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            zf.writestr(info, path.read_bytes(), compresslevel=9)


def verify_zip(stage: Path, path: Path) -> None:
    expected = {
        f"{ARCHIVE_ROOT}/{item.relative_to(stage).as_posix()}": sha256(item)
        for item in files(stage)
    }
    with zipfile.ZipFile(path) as zf:
        actual = {
            info.filename: hashlib.sha256(zf.read(info)).hexdigest()
            for info in zf.infolist()
            if not info.is_dir()
        }
    if actual != expected:
        raise SystemExit("ZIP payload differs from the verified staging tree")


def preflight(cell_index: Path) -> tuple[list[tuple[Path, str, str]], list[dict]]:
    roster = source_roster()
    for path, _, _ in roster:
        validate_task(path)
    rows = normalize_cell_index(cell_index)
    validate_scoreboards(rows)
    validate_control_index()
    return roster, rows


def build(cell_index: Path, force: bool) -> None:
    roster, rows = preflight(cell_index)
    OUTPUT.mkdir(parents=True, exist_ok=True)
    existing = [path for path in (STAGING, ZIP_PATH, ZIP_SHA) if path.exists()]
    if existing and not force:
        names = ", ".join(str(path.relative_to(ROOT)) for path in existing)
        raise SystemExit(f"refusing to overwrite {names}; rerun with --force")

    with tempfile.TemporaryDirectory(prefix="artifact-build-", dir=OUTPUT) as temp_name:
        temp = Path(temp_name)
        stage = temp / "artifact-staging"
        (stage / "tasks").mkdir(parents=True)
        for src, group, task in roster:
            name = task if task.startswith("perfprep-") else f"perfprep-{task}"
            copy_task(src, stage / "tasks" / group / name)

        stage_data(stage, rows)
        (stage / "scripts").mkdir()
        recompute = stage / "scripts/recompute.py"
        recompute.write_text(RECOMPUTE)
        recompute.chmod(0o755)
        # Recompute the paper-facing claims from the shipped data only.
        verifier = stage / "scripts/verify_claims.py"
        verifier.write_text(
            subprocess.run([sys.executable, str(ROOT / "scripts/artifact_verify_claims.py")],
                           capture_output=True, text=True, check=True).stdout)
        verifier.chmod(0o755)
        regression = stage / "scripts/regression_check.py"
        regression.write_text(REGRESSION_CHECK)
        regression.chmod(0o755)
        (stage / "README.md").write_text(README)
        (stage / "LICENSE").write_text(LICENSE)
        write_metadata(stage, rows)

        subprocess.run([sys.executable, str(recompute)], cwd=stage, check=True)
        subprocess.run([sys.executable, str(recompute), "--check"], cwd=stage, check=True)
        subprocess.run([sys.executable, str(verifier), "--check"], cwd=stage, check=True)
        subprocess.run([sys.executable, str(regression)], cwd=stage, check=True)
        # regression_check imports recompute, so running it writes a .pyc that
        # embeds the absolute build path and the author's username. The scan
        # catches it, but it must not reach the manifest either.
        for cache in stage.rglob("__pycache__"):
            shutil.rmtree(cache)
        scan(stage)
        manifest_count = write_manifest(stage)
        scan(stage)
        verify_manifest(stage)

        temp_zip = temp / ZIP_PATH.name
        write_zip(stage, temp_zip)
        verify_zip(stage, temp_zip)
        zip_digest = sha256(temp_zip)

        if STAGING.exists():
            shutil.rmtree(STAGING)
        shutil.move(stage, STAGING)
        os.replace(temp_zip, ZIP_PATH)
        ZIP_SHA.write_text(f"{zip_digest}  {ZIP_PATH.name}\n")

    print(
        f"OK: 17 scored tasks + 11 controls, 442 one-shot cells, "
        f"{manifest_count} manifested files"
    )
    print(f"staging: {STAGING.relative_to(ROOT)}")
    print(f"zip: {ZIP_PATH.relative_to(ROOT)} ({ZIP_PATH.stat().st_size / 1e6:.1f} MB)")
    print(f"sha256: {sha256(ZIP_PATH)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cell-index",
        type=Path,
        default=ROOT / "data/canonical_cell_index.json",
        help="canonical list of 442 model/tier/task/verdict records",
    )
    parser.add_argument("--check", action="store_true", help="run preflight only")
    parser.add_argument("--force", action="store_true", help="replace only this builder's outputs")
    args = parser.parse_args()
    path = args.cell_index if args.cell_index.is_absolute() else ROOT / args.cell_index
    if args.check:
        roster, rows = preflight(path)
        print(
            f"OK: {len(roster)} task directories and {len(rows)} canonical cells "
            "match all aggregate scoreboards"
        )
        return
    build(path, args.force)


if __name__ == "__main__":
    main()
