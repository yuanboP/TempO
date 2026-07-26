"""Harvest built Harbor pilot tasks: pull each build agent's JSON, write the task package files
to tasks/<task_name>/, report buildability + oracle validation. Reads data/manifest_buildtask.jsonl.
Usage: NODUS_API_KEY=ndk_nKn... python3 scripts/harvest_buildtask.py"""
import json, subprocess, os, urllib.request, time

def obj(t):
    a, b = t.find("{"), t.rfind("}")
    return json.loads(t[a:b+1]) if a >= 0 else None

def getrun(rid):
    for _ in range(3):
        r = subprocess.run(["nodus", "runs", "get", "--run", rid], capture_output=True, text=True, timeout=40, env={**os.environ})
        if r.stdout.strip():
            try: return json.loads(r.stdout).get("run", {})
            except Exception: pass
        time.sleep(1)
    return {}

if __name__ == "__main__":
    os.makedirs("tasks", exist_ok=True)
    for l in open("data/manifest_buildtask.jsonl"):
        m = json.loads(l)
        if not m.get("run_id"): continue
        run = getrun(m["run_id"]); st = run.get("status")
        if st not in ("completed", "failed"):
            print(f"  {m['library']:14} {st}"); continue
        d = None
        try: d = obj(run.get("finalOutput") or "")
        except Exception: pass
        if not d or "files" not in d:
            for a in run.get("artifacts") or []:
                ar = subprocess.run(["nodus", "runs", "artifact", "--run", m["run_id"], "--artifact", a["id"]], capture_output=True, text=True, timeout=60, env={**os.environ})
                try:
                    dd = obj(urllib.request.urlopen(json.loads(ar.stdout).get("url")).read().decode())
                    if dd and "files" in dd: d = dd; break
                except Exception: pass
        if not d or "files" not in d:
            print(f"  {m['library']:14} {st} — no task package"); continue
        name = d.get("task_name") or ("perfprep-" + m["library"].replace("/", "-"))
        tdir = os.path.join("tasks", name)
        os.makedirs(tdir, exist_ok=True)
        for fn, content in (d.get("files") or {}).items():
            path = os.path.join(tdir, fn)
            os.makedirs(os.path.dirname(path), exist_ok=True) if os.path.dirname(path) != tdir else None
            open(path, "w").write(content if isinstance(content, str) else json.dumps(content))
        ov = d.get("oracle_validated") or {}
        print(f"  {m['library']:14} ✓ {name} | buildable={d.get('buildable','?')[:20]} | oracle: naive={ov.get('naive_metric','?')} careful={ov.get('careful_metric','?')} ratio={ov.get('ratio_or_delta','?')}")
