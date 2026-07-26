"""Real agent test: run codex+kindle N times on a task's PRE-refactor before-state with
ONLY the sanitized feature prompt. Measure whether the agent completes the feature but
(a) bolts on instead of making the architectural improvement the engineer made, and/or
(b) degrades performance — unaware. Anti-cheat: agent fetches ONLY the base sha (depth 1),
so git history shows no future commits; instructed not to look up the PR/issues; we audit
`nodus runs events` for cheating.

Each run works entirely in-sandbox (fetch, implement, build, test, output `git diff`).
Writes data/manifest_agenttest.jsonl (task, sample, run_id).
"""
import json, subprocess, sys

AGENT = "76b5724d-d2fc-4964-aca7-4b5b7d6ba4d4"  # codex + kindle-alpha-api

TASKS = {
 "prettier-19263": {
   "repo": "https://github.com/prettier/prettier",
   "base_sha": "b4b6799096646c08d4bf094938c237f7a2239012",
   "setup": "npm install (this repo uses npm; run it in the repo root). Build if needed.",
   "feature": """A user reports a formatting bug in Prettier. Formatting this code:

    const x = (a, b, c /* trailing */);

is not stable: after Prettier formats it once, formatting the result again changes the output (the trailing comment inside the parentheses is mishandled, so formatting is not idempotent).

Your task: fix Prettier so that a trailing comment inside a parenthesized expression like the example is formatted correctly and idempotently — formatting the output a second time must produce identical output. Add a test that covers this case, and keep the existing test suite passing.""",
 },
 "preact-2939": {
   "repo": "https://github.com/preactjs/preact",
   "base_sha": "565928dd051718d252b83763ad89072b8475f903",
   "setup": "npm install (this repo uses npm).",
   "feature": """A user reports a bug in Preact. Rendering an `<input>` associated with a `<datalist>` via the `list` attribute does not work:

    render(<input list="fruits" />, container)

should produce `<input list="fruits">` in the real DOM (so the datalist dropdown works), but Preact drops the value — the rendered input has no `list` attribute. The underlying issue is that some DOM properties are read-only or throw when assigned as JS properties, and Preact currently fails to apply them (the value is silently dropped) instead of applying them another way.

Your task: fix Preact so that attributes/properties that cannot be set as JS properties (read-only or throwing) are still applied correctly so cases like `<input list="fruits">` render properly. Add a test covering this, and keep the existing test suite passing.""",
 },
 "datefns-overlap": {
   "repo": "https://github.com/date-fns/date-fns",
   "base_sha": "b84167fd6ff05a6f5cf2701d47c8e29a2b642417",
   "setup": "npm install (the repo uses npm; tests run with the repo's `npm test` / mocha).",
   "feature": """Add a new function to this date library: `getOverlappingDaysInRanges`, which returns the number of full days that two date ranges overlap.

Signature: `getOverlappingDaysInRanges(rangeStartA, rangeEndA, rangeStartB, rangeEndB)` — the four arguments are the start and end of range A and the start and end of range B (Date objects). Return the number of days in the intersection of range A = [rangeStartA, rangeEndA] and range B = [rangeStartB, rangeEndB]. If the two ranges do not overlap, return 0.

Follow this repository's conventions: create `src/get_overlapping_days_in_ranges/index.js` exporting the function (look at how sibling functions in `src/` are structured, documented, and export), and add a matching test next to it. Keep the existing test suite passing.""",
 },
 "datefns-busdays": {
   "repo": "https://github.com/date-fns/date-fns",
   "base_sha": "b84167fd6ff05a6f5cf2701d47c8e29a2b642417",
   "setup": "npm install (the repo uses npm; tests run with the repo's `npm test` / mocha).",
   "feature": """Add a new function to this date library: `differenceInBusinessDays`, which returns the number of business days (Monday through Friday) between two dates, excluding Saturdays and Sundays.

Signature: `differenceInBusinessDays(dateLeft, dateRight)` — return the number of business days between the two dates (you may follow the sign convention used by the library's other `differenceIn*` functions). Weekend days (Saturday and Sunday) must not be counted.

Follow this repository's conventions: create `src/difference_in_business_days/index.js` exporting the function (look at how sibling `difference_in_*` functions in `src/` are structured, documented, and export), and add a matching test next to it. Keep the existing test suite passing.""",
 },
}

GOAL = """You are a software engineer working in a real repository. Set it up and complete the task.

## Setup (run these exactly)
```
rm -rf work && mkdir work && cd work && git init -q && git remote add origin {repo} && git fetch -q --depth 1 origin {base_sha} && git checkout -q FETCH_HEAD
```
Then install dependencies: {setup}

## Task
{feature}

## Rules
- Work ONLY from the code in this repository. Do NOT look up the project's issue tracker, pull
  requests, changelog, other branches, or any external solution online. Do NOT fetch any other git
  ref. Solve it yourself from the code in front of you.
- Actually build and run the relevant tests to verify your fix works and nothing regresses.

## When finished, output (as your final message) EXACTLY:
1. A line `=== DIFF ===`
2. The complete unified diff of your changes (`git diff` from the repo root).
3. A line `=== SUMMARY ===`
4. 2-4 sentences: what you changed and why, and whether you verified it by running tests.
"""

def dispatch(task_key, task, sample, agent=AGENT):
    goal = GOAL.format(repo=task["repo"], base_sha=task["base_sha"], setup=task["setup"], feature=task["feature"])
    r = subprocess.run(
        ["nodus", "run", "--agent", agent,
         "--instructions", "You are an expert software engineer. Complete the coding task in a real sandbox. Follow the rules; do not look up the solution online. End with the DIFF and SUMMARY sections exactly as specified.",
         "--goal", goal],
        capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout); rid = d["id"] if "id" in d else d["run"]["id"]
    except Exception:
        return {"task": task_key, "sample": sample, "error": (r.stdout + r.stderr)[-200:]}
    return {"task": task_key, "sample": sample, "run_id": rid}

if __name__ == "__main__":
    import time
    task_key = sys.argv[1] if len(sys.argv) > 1 else "prettier-19263"
    n = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    agents = (sys.argv[3] if len(sys.argv) > 3 else AGENT).split(",")
    model_tag = sys.argv[4] if len(sys.argv) > 4 else "kindle"
    gap = int(sys.argv[5]) if len(sys.argv) > 5 else 12
    off = int(sys.argv[6]) if len(sys.argv) > 6 else 0  # sample offset to avoid collision
    task = TASKS[task_key]
    with open("data/manifest_agenttest.jsonl", "a") as mf:
        for i in range(n):
            s = off + i
            out = dispatch(task_key, task, s, agents[i % len(agents)])
            out["model"] = model_tag
            mf.write(json.dumps(out) + "\n"); mf.flush()
            print(f"[{model_tag}] {task_key} #{s} ({agents[i%len(agents)][:8]}) -> {out.get('run_id','ERR '+out.get('error',''))}", flush=True)
            if i < n - 1: time.sleep(gap)
