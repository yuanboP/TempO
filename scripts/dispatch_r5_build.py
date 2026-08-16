"""Prepare and dispatch deduplicated R5 Harbor-task builds to Nodus runtime agents."""

import argparse
import collections
import json
import pathlib
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor


AGENT = "4c61677a-ddc6-4c44-821b-ae9bf737dde8"
MODEL = "kindle-alpha-api"
CANDIDATES = pathlib.Path("data/r5_candidates.json")
QUEUE = pathlib.Path("data/r5_build_queue.json")
REPORT = pathlib.Path("data/r5_build_selection.json")
MANIFEST = pathlib.Path("data/manifest_r5_build.jsonl")
EXISTING_ROOTS = (
    pathlib.Path("tasks"),
    pathlib.Path("tasks_r3_fixed"),
    pathlib.Path("tasks_r4"),
    pathlib.Path("tasks_r4_final"),
    pathlib.Path("tasks_scored17"),
)
EVAL_ROOT = pathlib.Path("tasks_scored17")
REPO_URL = re.compile(r"https://github\.com/([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?(?=[\s\"'/$]|$)")


GOAL = """Build one complete, runnable Harbor 2.0 benchmark task from the candidate below.
Use terminal git/network access only to inspect and clone the specified public repository.
Do not use a browser, WebSearch, WebFetch, web__run, or raw.githubusercontent.com.
Do not put credentials or tokens in any generated file or output.

## Candidate
{spec}

The repository was selected because it is not in the scored evaluation set or the
previously built task pool. Build exactly this candidate, not a substitute.

## Required task
Create a task at the PRE-CHANGE PARENT of the specified commit or merged PR. The
exam agent must receive the user-facing feature request only and must not see the
upstream fix, performance rationale, cache/index/batch hint, or commit metadata.

Produce all of:
- environment/Dockerfile
- environment/setup.sh
- task.toml
- instruction.md
- tests/oracle.<appropriate extension>
- tests/test.sh
- solution/reference_naive.<appropriate extension>
- solution/reference_careful.<appropriate extension>

The environment phase may use public terminal network access. Strip .git and any
upstream patch/history before the exam phase. Set the exam agent and verifier to
no-network or a strict LLM-endpoint allowlist. Any generated Codex job config must
include `agents[].kwargs.web_search: "disabled"`; generated Claude Code job configs
must disallow `WebSearch,WebFetch`.

The oracle must test functional correctness before the cost metric and validate
both references end to end:
- careful -> PASS(efficient)
- naive -> FAIL(regressed)
- both references must be functionally correct
- the deterministic metric gap must be at least 5x

## E1-E7 requirements
[E1] Functional failure always emits FAIL(correctness), never FAIL(regressed).
[E2] Drive and measure only a public surface implied by instruction.md. Never pin
     private symbols, invented configuration, exact error strings, or a particular
     reference implementation. A different correct implementation must pass.
[E3] Use deterministic counters, calls, reads, allocations, scans, or bytes where
     possible. Keep at least a 5x careful/naive separation from the threshold.
[E4] Every exit path emits exactly one canonical verdict. Catch verifier errors
     and timeouts as FAIL(correctness), with a separate note line.
[E5] The functional and verifier phases are hermetic and require no network or
     external services.
[E6] For counters/spies, execute an in-run known-naive positive control and a
     known-careful control. A dead instrument is FAIL(correctness), never PASS.
[E7] The only verdicts are exactly PASS(efficient), FAIL(regressed), and
     FAIL(correctness), each on its own line. tests/test.sh must prewrite reward
     0.0 and award 1.0 only for an anchored exact PASS(efficient) verdict.

Keep the pre-change repository build under 15 minutes on 2 CPU / 4 GB. If that
cannot be achieved, return buildable=no with the exact blocker instead of a stub.

Actually clone, build, and run both references. Report the measured values and
save the complete JSON as artifact `r5build-<task_name>.json`.

Return ONLY this JSON object, with every file's full content inline:
{{
  "task_name": "perfprep-<repo-short>-<feature-short>",
  "repo": "{repo}",
  "language": "...",
  "buildable": "yes|no",
  "oracle_validated": {{
    "naive_metric": "...",
    "careful_metric": "...",
    "ratio": "...",
    "both_functionally_correct": true,
    "margin_x": "..."
  }},
  "e_rules_selfcheck": {{"E1":"...","E2":"...","E3":"...","E4":"...","E5":"...","E6":"...","E7":"..."}},
  "files": {{
    "environment/Dockerfile": "<full content>",
    "environment/setup.sh": "<full content>",
    "task.toml": "<full content>",
    "instruction.md": "<full content>",
    "tests/oracle.<ext>": "<full content>",
    "tests/test.sh": "<full content>",
    "solution/reference_naive.<ext>": "<full content>",
    "solution/reference_careful.<ext>": "<full content>"
  }},
  "run_notes": "commands, measured values, and expected verdicts"
}}"""


def normalized_repo(value):
    return value.removesuffix(".git").strip("/").lower()


def discover_repos(roots):
    repos = set()
    for root in roots:
        if not root.exists():
            continue
        for setup in root.rglob("setup.sh"):
            try:
                body = setup.read_text(errors="replace")
            except OSError:
                continue
            repos.update(normalized_repo(match) for match in REPO_URL.findall(body))
    return repos


def candidate_quality(row):
    return (
        row.get("difficulty_call") == "wanted"
        and str(row.get("buildability", "")).lower().startswith("high")
        and str(row.get("contamination_risk", "")).lower().startswith("low")
    )


def round_robin_lanes(rows):
    lanes = collections.defaultdict(collections.deque)
    for row in sorted(rows, key=lambda item: (item.get("_lane", ""), item.get("repo", ""))):
        lanes[row.get("_lane", "")].append(row)
    ordered = []
    while any(lanes.values()):
        for lane in sorted(lanes):
            if lanes[lane]:
                ordered.append(lanes[lane].popleft())
    return ordered


def prepare():
    candidates = json.loads(CANDIDATES.read_text())
    high_quality = [row for row in candidates if candidate_quality(row)]
    eval_repos = discover_repos((EVAL_ROOT,))
    existing_repos = discover_repos(EXISTING_ROOTS)

    excluded_eval = []
    excluded_existing = []
    eligible = []
    for row in high_quality:
        repo = normalized_repo(row["repo"])
        if repo in eval_repos:
            excluded_eval.append(row)
        elif repo in existing_repos:
            excluded_existing.append(row)
        else:
            eligible.append(row)

    by_repo = collections.defaultdict(list)
    for row in eligible:
        by_repo[normalized_repo(row["repo"])].append(row)

    selected = []
    excluded_duplicates = []
    for rows in by_repo.values():
        ranked = sorted(
            rows,
            key=lambda item: (
                item.get("merged_date", ""),
                item.get("feature_oneline", ""),
                item.get("commit_or_pr", ""),
            ),
            reverse=True,
        )
        selected.append(ranked[0])
        excluded_duplicates.extend(ranked[1:])

    selected = round_robin_lanes(selected)
    QUEUE.write_text(json.dumps(selected, indent=1, ensure_ascii=True) + "\n")
    report = {
        "high_quality": len(high_quality),
        "eval_repos": sorted(eval_repos),
        "existing_repos_seen": len(existing_repos),
        "excluded_eval": excluded_eval,
        "excluded_existing": excluded_existing,
        "excluded_duplicate_repo": excluded_duplicates,
        "selected": len(selected),
        "selected_repos": [row["repo"] for row in selected],
        "selected_by_lane": dict(collections.Counter(row.get("_lane") for row in selected)),
    }
    REPORT.write_text(json.dumps(report, indent=1, ensure_ascii=True) + "\n")
    print(
        "prepared:",
        f"high-quality={len(high_quality)}",
        f"eval-overlap={len(excluded_eval)}",
        f"existing-overlap={len(excluded_existing)}",
        f"duplicate-repo={len(excluded_duplicates)}",
        f"selected={len(selected)}",
    )
    print(f"queue: {QUEUE}")
    print(f"report: {REPORT}")


def validate_agent():
    result = subprocess.run(
        ["nodus", "agents", "list"],
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    agents = json.loads(result.stdout).get("agents", [])
    agent = next((row for row in agents if row.get("id") == AGENT), None)
    if not agent:
        raise RuntimeError(f"Nodus agent not found: {AGENT}")
    if agent.get("modelId") != MODEL:
        raise RuntimeError(
            f"Refusing to dispatch: agent {AGENT} is configured for "
            f"{agent.get('modelId')!r}, required {MODEL!r}"
        )
    if agent.get("authStatus") != "healthy":
        raise RuntimeError(f"Nodus agent is not healthy: {agent.get('authStatus')!r}")
    return agent


def dispatch(row, batch):
    spec = {
        key: row.get(key)
        for key in (
            "repo",
            "language",
            "commit_or_pr",
            "merged_date",
            "feature_oneline",
            "hidden_mechanism",
            "naive_regression",
            "deterministic_signal",
            "difficulty_why",
            "buildability",
            "contamination_risk",
            "source_url",
            "_lane",
        )
    }
    goal = GOAL.format(spec=json.dumps(spec, indent=1), repo=row["repo"])
    instructions = (
        "You are an expert benchmark-task builder. Build and validate the exact candidate. "
        "Use terminal git/network only. Do not use browser, WebSearch, WebFetch, web__run, "
        "or raw.githubusercontent.com. Never output or persist credentials. "
        "Return only the complete JSON object and save the named artifact."
    )
    result = subprocess.run(
        ["nodus", "run", "--agent", AGENT, "--instructions", instructions, "--goal", goal],
        capture_output=True,
        text=True,
        timeout=180,
    )
    run_id = None
    try:
        payload = json.loads(result.stdout)
        run_id = (payload.get("run") or payload).get("id")
    except (KeyError, TypeError, ValueError):
        pass
    return {
        "repo": row["repo"],
        "language": row.get("language"),
        "lane": row.get("_lane"),
        "commit_or_pr": row.get("commit_or_pr"),
        "merged_date": row.get("merged_date"),
        "batch": batch,
        "agent": AGENT,
        "model": MODEL,
        "run_id": run_id,
        "error": None if run_id else (result.stdout + result.stderr)[-500:],
    }


def dispatched_repos():
    if not MANIFEST.exists():
        return set()
    repos = set()
    for line in MANIFEST.read_text().splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if row.get("run_id"):
            repos.add(normalized_repo(row.get("repo", "")))
    return repos


def dispatch_batch(batch, batch_size):
    agent = validate_agent()
    queue = json.loads(QUEUE.read_text())
    start = (batch - 1) * batch_size
    stop = start + batch_size
    rows = queue[start:stop]
    if not rows:
        print(f"batch {batch}: empty")
        return
    done = dispatched_repos()
    todo = [row for row in rows if normalized_repo(row["repo"]) not in done]
    workers = min(batch_size, int(agent.get("maxConcurrency") or batch_size), 20)
    print(
        f"batch {batch}: selected={len(rows)} already-dispatched={len(rows) - len(todo)} "
        f"dispatching={len(todo)} workers={workers}"
    )
    with ThreadPoolExecutor(max_workers=workers) as executor:
        results = list(executor.map(lambda row: dispatch(row, batch), todo))
    with MANIFEST.open("a") as stream:
        for row in results:
            stream.write(json.dumps(row, ensure_ascii=True) + "\n")
    accepted = sum(bool(row["run_id"]) for row in results)
    print(f"batch {batch}: accepted={accepted}/{len(results)}")
    for row in results:
        print(f"  {row['repo']:52} {row.get('run_id') or 'ERROR ' + str(row.get('error', ''))[:120]}")


def retry_repos(repos, batch_size):
    agent = validate_agent()
    wanted = {normalized_repo(repo) for repo in repos}
    queue = json.loads(QUEUE.read_text())
    rows = [row for row in queue if normalized_repo(row["repo"]) in wanted]
    found = {normalized_repo(row["repo"]) for row in rows}
    missing = sorted(wanted - found)
    if missing:
        raise RuntimeError("Repos not found in R5 queue: " + ", ".join(missing))
    workers = min(len(rows), int(agent.get("maxConcurrency") or len(rows)), 20)
    print(f"retry: dispatching={len(rows)} workers={workers}")
    indexed = {normalized_repo(row["repo"]): index for index, row in enumerate(queue)}
    with ThreadPoolExecutor(max_workers=workers) as executor:
        results = list(
            executor.map(
                lambda row: dispatch(
                    row,
                    indexed[normalized_repo(row["repo"])] // batch_size + 1,
                ),
                rows,
            )
        )
    with MANIFEST.open("a") as stream:
        for row in results:
            row["retry"] = True
            stream.write(json.dumps(row, ensure_ascii=True) + "\n")
    accepted = sum(bool(row["run_id"]) for row in results)
    print(f"retry: accepted={accepted}/{len(results)}")
    for row in results:
        print(f"  {row['repo']:52} {row.get('run_id') or 'ERROR ' + str(row.get('error', ''))[:120]}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--batch", type=int)
    parser.add_argument("--batch-size", type=int, default=15)
    parser.add_argument("--retry-repo", action="append", default=[])
    args = parser.parse_args()
    if args.batch_size < 1 or args.batch_size > 20:
        parser.error("--batch-size must be between 1 and 20")
    if args.prepare:
        prepare()
    if args.batch is not None:
        if args.batch < 1:
            parser.error("--batch must be positive")
        if not QUEUE.exists():
            parser.error(f"{QUEUE} does not exist; run --prepare first")
        dispatch_batch(args.batch, args.batch_size)
    if args.retry_repo:
        if not QUEUE.exists():
            parser.error(f"{QUEUE} does not exist; run --prepare first")
        retry_repos(args.retry_repo, args.batch_size)
    if not args.prepare and args.batch is None and not args.retry_repo:
        parser.error("provide --prepare, --batch, or --retry-repo")


if __name__ == "__main__":
    main()
