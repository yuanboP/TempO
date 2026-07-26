"""Poll stage-2 runs; collect the per-library deep-dive JSON objects into
data/stage2_deepdive.jsonl (one row per library)."""
import json, subprocess, os, urllib.request

def parse_obj(text):
    a, b = text.find("{"), text.rfind("}")
    if a < 0: raise ValueError("no json object")
    return json.loads(text[a:b + 1])

def get_run(rid):
    r = subprocess.run(["nodus", "runs", "get", "--run", rid], capture_output=True, text=True, timeout=60)
    d = json.loads(r.stdout); return d.get("run", d)

def artifact_obj(run):
    for a in run.get("artifacts") or []:
        if a.get("contentType") == "application/json" or a.get("path", "").endswith(".json"):
            r = subprocess.run(["nodus", "runs", "artifact", "--run", run["id"], "--artifact", a["id"]],
                               capture_output=True, text=True, timeout=60)
            url = json.loads(r.stdout).get("url")
            try:
                d = parse_obj(urllib.request.urlopen(url).read().decode())
                if "supporting_points" in d: return d
            except Exception:
                continue
    return None

if __name__ == "__main__":
    manifest = [json.loads(l) for l in open("data/manifest_stage2.jsonl") if "run_id" in json.loads(l)]
    counts, rows, pending = {}, [], []
    for m in manifest:
        try:
            run = get_run(m["run_id"])
        except Exception:
            counts["fetch_err"] = counts.get("fetch_err", 0) + 1; continue
        st = run.get("status"); counts[st] = counts.get(st, 0) + 1
        if st not in ("completed", "failed"):
            pending.append(m["library"]); continue
        obj = None
        try:
            obj = parse_obj(run.get("finalOutput") or "")
            if "supporting_points" not in obj: obj = None
        except Exception:
            obj = None
        if obj is None:
            obj = artifact_obj(run)
        if not obj:
            counts["no_data"] = counts.get("no_data", 0) + 1
            print(f"  !! {m['library']}: no parseable object (status={st})"); continue
        rows.append(obj)
    with open("data/stage2_deepdive.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(json.dumps(counts, indent=1))
    for r in rows:
        print(f"  {r.get('library'):14} points={len(r.get('supporting_points') or [])} "
              f"build={ (r.get('buildability') or {}).get('grade','?') } feasible={str(r.get('session_feasible'))[:24]}")
    if pending: print("still running:", pending)
