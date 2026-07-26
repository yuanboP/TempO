"""Dispatch one Nodus run per public trial: extract per-command declared-vs-expected
duration data for the watershed analysis. Judge/agent = kindle-alpha-api (Nodus default).
Writes data/manifest_classify.jsonl."""
import json, subprocess, sys, os

AGENT = "50616515-0480-4a67-a498-df56b265fc41"
RES = "https://huggingface.co/datasets/harborframework/terminal-bench-2-leaderboard/resolve/main"

GOAL = """Extract per-command timing-estimate data from one Terminal-Bench trajectory.

Download this public file (no auth): {res}/{trial}/agent/trajectory.json
Parse it with python. Walk the steps in order. For every agent step that issues a
NON-EMPTY bash command (tool_calls keystrokes not blank), emit one record:

- cmd: the command's first line, normalized to a template <=60 chars (strip absolute paths, hashes, numbers, quoted strings)
- declared: the tool_call's declared `duration` (seconds the model asked the harness to wait)
- expected_class: your estimate of how long this command ACTUALLY takes, one of:
    "instant"  (<1s: ls, cat, cd, echo, pwd, chmod, writing a small file, sed, grep)
    "seconds"  (1-10s: small python script, short test, pip show)
    "tens"     (10-60s: moderate build step, medium test suite, small install)
    "minutes"  (>60s: full compile, model training, large apt/pip install, downloads)
    "variable" (genuinely unpredictable / depends on state)
- needed_wait: integer — how many empty-keystroke "wait longer" steps immediately follow this command (0 if none). This signals the command was NOT done when captured (the model UNDER-estimated).

Print ONLY this JSON object (no markdown fence, no prose):
{{"trial": "{trial_short}", "model": "{model}", "n_cmds": 0, "commands": [
  {{"cmd": "<=60 chars", "declared": 0.0, "expected_class": "instant", "needed_wait": 0}}
]}}
Be accurate and conservative on expected_class. Include every non-empty command.
"""

def dispatch(trial_path, submission):
    trial_short = trial_path.split("/")[-1]
    model = submission.split("__", 1)[-1]
    goal = GOAL.format(res=RES, trial=trial_path, trial_short=trial_short, model=model)
    r = subprocess.run(
        ["nodus", "run", "--agent", AGENT,
         "--instructions", "Complete the goal. Your final message must be only the JSON object.",
         "--goal", goal],
        capture_output=True, text=True, timeout=120)
    try:
        d = json.loads(r.stdout)
        run_id = d["id"] if "id" in d else d["run"]["id"]
    except Exception:
        return {"trial_path": trial_path, "submission": submission, "error": (r.stdout + r.stderr)[-200:]}
    return {"trial_path": trial_path, "submission": submission, "run_id": run_id}

if __name__ == "__main__":
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    trials = [json.loads(l) for l in open("data/trials.jsonl")]
    done = set()
    if os.path.exists("data/manifest_classify.jsonl"):
        done = {json.loads(l)["trial_path"] for l in open("data/manifest_classify.jsonl") if "run_id" in json.loads(l)}
    todo = [t for t in trials if t["trial_path"] not in done]
    if limit: todo = todo[:limit]
    with open("data/manifest_classify.jsonl", "a") as mf:
        for i, t in enumerate(todo):
            rec = dispatch(t["trial_path"], t["submission"])
            mf.write(json.dumps(rec) + "\n"); mf.flush()
            print(f"[{i+1}/{len(todo)}] {t['trial_path'].split('/')[-1][:40]} -> {rec.get('run_id','ERROR')}", flush=True)
