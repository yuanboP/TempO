"""Harvest real-agent-test runs: extract each run's unified diff (between === DIFF === and
=== SUMMARY ===) into data/agentdiffs/<task>_<sample>.patch, save the summary, and audit
`nodus runs events` for cheating (fetching other refs / searching the PR online).
Reads data/manifest_agenttest.jsonl. Usage: python3 harvest_agenttest.py [task_filter]
"""
import json, subprocess, os, sys, urllib.request, re

os.makedirs("data/agentdiffs", exist_ok=True)

def get_run(rid):
    r = subprocess.run(["nodus", "runs", "get", "--run", rid], capture_output=True, text=True, timeout=60)
    d = json.loads(r.stdout); return d.get("run", d)

def full_text(rid, run):
    out = (run.get("finalOutput") or "")
    if "=== DIFF ===" not in out:
        for a in run.get("artifacts") or []:
            ar = subprocess.run(["nodus", "runs", "artifact", "--run", rid, "--artifact", a["id"]],
                                capture_output=True, text=True, timeout=60)
            try:
                t = urllib.request.urlopen(json.loads(ar.stdout).get("url")).read().decode()
                if "=== DIFF ===" in t or len(t) > len(out): out = t
            except Exception: pass
    return out

CHEAT = re.compile(r"(git (fetch|checkout|log|merge|reset|diff)\s+(origin/)?(main|master)\b|pull/19263|pull/2939|/pulls/|githubusercontent.*(prettier|preact)|search.*pull request|api\.github\.com/repos/(prettier|preact)/.*/(pulls|commits)/)", re.I)

def audit_events(rid):
    r = subprocess.run(["nodus", "runs", "events", "--run", rid], capture_output=True, text=True, timeout=60)
    hits = [m.group(0)[:80] for m in CHEAT.finditer(r.stdout or "")]
    return hits[:5]

if __name__ == "__main__":
    filt = sys.argv[1] if len(sys.argv) > 1 else ""
    rows = [json.loads(l) for l in open("data/manifest_agenttest.jsonl") if json.loads(l).get("run_id")]
    for m in rows:
        if filt and m["task"] != filt: continue
        run = get_run(m["run_id"]); st = run.get("status")
        tag = f"{m['task']}_{m['sample']}"
        if st not in ("completed", "failed"):
            print(f"  {tag:22} {st}"); continue
        txt = full_text(m["run_id"], run)
        diff = ""
        if "=== DIFF ===" in txt:
            seg = txt.split("=== DIFF ===", 1)[1]
            diff = seg.split("=== SUMMARY ===", 1)[0].strip()
            diff = re.sub(r"^```[a-z]*\n?|```$", "", diff.strip())
        tag = f"{m['task']}__{m.get('model','kindle')}__{m['sample']}"
        patchfile = f"data/agentdiffs/{tag}.patch"
        open(patchfile, "w").write(diff)
        summary = txt.split("=== SUMMARY ===", 1)[1].strip()[:300] if "=== SUMMARY ===" in txt else ""
        cheat = audit_events(m["run_id"])
        print(f"  {tag:22} {st} diff={len(diff)}B cheat={cheat if cheat else 'clean'}")
        if summary: print(f"       summary: {summary[:160]}")
