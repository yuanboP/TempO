"""Consolidated model x task eval. Applies each agent patch to the right before-state,
runs the task's oracle, reverts, and prints a verdict table grouped by (task, model).
Patch files: data/agentdiffs/<task>__<model>__<sample>.patch
"""
import subprocess, glob, os, re, json
from collections import defaultdict

HERE = "/Users/aaronpang/orca/projects/Temporal Observability for Coding Agents"
CFG = {
 "prettier-19263": {"repo": "/tmp/prettier_pilot", "kind": "prettier"},
 "datefns-overlap": {"repo": "/tmp/datefns_pilot", "kind": "node", "oracle": "scripts/eval_datefns.js"},
 "datefns-busdays": {"repo": "/tmp/datefns_pilot", "kind": "node", "oracle": "scripts/eval_datefns_busdays.js"},
 "preact-2939":    {"repo": None, "kind": "structural"},
}

def sh(cmd, cwd):
    return subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True)

def revert(repo):
    sh("git checkout -- . && git clean -fdq -e node_modules", repo)

def apply(repo, ap):
    for cmd in (f"git apply --whitespace=nowarn '{ap}'", f"git apply --3way '{ap}'", f"patch -p1 < '{ap}'"):
        if sh(cmd, repo).returncode == 0: return True
    return False

def eval_one(task, repo, kind, oracle, ap):
    if not apply(repo, ap): return "APPLY-FAIL"
    try:
        if kind == "prettier":
            r = subprocess.run(["python3", "scripts/eval_prettier.py", repo], capture_output=True, text=True, cwd=HERE)
            m = re.search(r"VERDICT:\s*(.+)", r.stdout)
            return m.group(1).strip() if m else "ORACLE-ERR"
        elif kind == "node":
            r = subprocess.run(["node", os.path.join(HERE, oracle), repo], capture_output=True, text=True)
            try: d = json.loads(r.stdout.strip().splitlines()[-1]); return f"{d['verdict']} ({d.get('ratio','?')}x, {d.get('agent_ms','?')}ms)"
            except Exception: return "ORACLE-ERR:" + r.stdout[-80:]
    finally:
        revert(repo)

if __name__ == "__main__":
    results = defaultdict(list)
    for p in sorted(glob.glob("data/agentdiffs/*__*__*.patch")):
        base = os.path.basename(p).replace(".patch", "")
        task, model, sample = base.split("__")
        cfg = CFG.get(task)
        if not cfg or cfg["kind"] == "structural":
            results[(task, model)].append("(structural-manual)" if os.path.getsize(p) else "empty"); continue
        if os.path.getsize(p) == 0:
            results[(task, model)].append("empty-diff"); continue
        v = eval_one(task, cfg["repo"], cfg["kind"], cfg.get("oracle"), os.path.abspath(p))
        results[(task, model)].append(v)
    for (task, model), vs in sorted(results.items()):
        print(f"\n### {task}  [{model}]  (n={len(vs)})")
        for v in vs: print("   ", v)
