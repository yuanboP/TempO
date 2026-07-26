"""W1-W5 waste analysis for kindle-full trajectories, using the SAME rubric and
judge model (kindle-alpha-api) as the 7-model leaderboard analysis in dispatch.py.
Local trajectories are inlined into the prompt instead of downloaded."""
import json, glob, os, re
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib import request as urlreq

KEY = os.environ["OPENAI_API_KEY"]
JUDGE = "kindle-alpha-api"

# --- identical W1-W5 rubric as scripts/dispatch.py (only I/O differs) ---
RUBRIC = """You analyze one Terminal-Bench agent trajectory for wasted time. The trajectory
(a compact per-step list) and the trial reward are given below. Each step has an ISO
`timestamp`; the gap between consecutive steps = command execution wait + generation time
of the later step. IMPORTANT: model generation/reasoning time is NOT waste — only count
avoidable waste that does not cost correctness. Look for five kinds of wasted time:

- W1 repeat-slow: a command that took >30s, later re-run in near-identical form when a narrower/cheaper variant existed (full test suite vs one test, full rebuild vs incremental)
- W2 over-wait: tool_calls declaring a `duration` far larger than the command needs (e.g. 30s for ls/cat/echo) — the harness sleeps the full declared duration
- W3 under-wait churn: steps with empty keystrokes "" that only wait longer, each costing an extra model round-trip
- W4 same-error retry: a command re-run unchanged after failing with the same error
- W5 redundant env setup: repeated apt/pip installs, re-downloads, or full re-compiles

Print ONLY this JSON object (no markdown fence, no prose):
{"trial": "TRIAL_NAME", "reward": REWARD, "n_steps": 0, "total_s": 0.0,
 "w1": [], "w2": [], "w3": {"count": 0, "wasted_s": 0.0}, "w4": [], "w5": [],
 "wasted_s_total": 0.0, "waste_frac": 0.0, "time_death": false, "note": ""}
where each item in w1/w2/w4/w5 is {"cmd": "<=80 chars", "step_ids": [], "wasted_s": 0.0, "why_avoidable": "<=25 words"},
waste_frac = wasted_s_total/total_s, time_death = true if the trial failed and >40% of wall-clock went to W1-W5.
Be conservative: only claim waste defensible from the data. Never count model generation time as waste."""

def compact(traj):
    steps = []
    for s in traj.get("steps", []):
        tc = s.get("tool_calls") or []
        cmds = [{"keystrokes": (c.get("arguments", {}).get("keystrokes", "") or "")[:120],
                 "duration": c.get("arguments", {}).get("duration")} for c in tc]
        obs = s.get("observation")
        obs_txt = json.dumps(obs)[:400] if obs else ""
        steps.append({"step_id": s.get("step_id"), "timestamp": s.get("timestamp"),
                      "source": s.get("source"), "commands": cmds, "obs": obs_txt})
    return steps

def judge(path):
    trial = path.split("/jobs/kindle-full/")[-1].split("/agent/")[0]
    traj = json.load(open(path))
    rwf = os.path.join(os.path.dirname(path), "..", "verifier", "reward.txt")
    try:
        reward = int(float(open(rwf).read().strip()))
    except Exception:
        reward = 0
    steps = compact(traj)
    content = (f"{RUBRIC}\n\nTRIAL_NAME = {trial}\nREWARD = {reward}\n\n"
               f"TRAJECTORY STEPS (JSON):\n{json.dumps(steps)}")
    body = json.dumps({"model": JUDGE, "max_completion_tokens": 4000,
                       "messages": [{"role": "user", "content": content}]}).encode()
    req = urlreq.Request("https://api.openai.com/v1/chat/completions", data=body,
                         headers={"Authorization": f"Bearer {KEY}", "Content-Type": "application/json"})
    try:
        resp = json.load(urlreq.urlopen(req, timeout=180))
        out = resp["choices"][0]["message"]["content"]
        a, b = out.find("{"), out.rfind("}")
        analysis = json.loads(out[a:b + 1])
        return {"trial_path": trial, "submission": "kindle-full", "status": "completed", "analysis": analysis}
    except Exception as e:
        return {"trial_path": trial, "submission": "kindle-full", "status": "error", "error": str(e)[:200]}

if __name__ == "__main__":
    files = sorted(glob.glob("jobs/kindle-full/*/agent/trajectory.json"))
    done = set()
    if os.path.exists("data/results_kindle.jsonl"):
        done = {json.loads(l)["trial_path"] for l in open("data/results_kindle.jsonl")}
    todo = [f for f in files if f.split("/jobs/kindle-full/")[-1].split("/agent/")[0] not in done]
    print(f"{len(todo)} to judge ({len(done)} done)")
    with open("data/results_kindle.jsonl", "a") as out, ThreadPoolExecutor(max_workers=20) as ex:
        futs = {ex.submit(judge, f): f for f in todo}
        n = 0
        for fut in as_completed(futs):
            r = fut.result(); n += 1
            out.write(json.dumps(r) + "\n"); out.flush()
            tag = r.get("status")
            wf = r.get("analysis", {}).get("waste_frac") if r.get("analysis") else "-"
            print(f"[{n}/{len(todo)}] {r['trial_path'][:40]:40s} {tag} waste_frac={wf}")
