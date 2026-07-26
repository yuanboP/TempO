"""Poll libhunt runs; collect the per-lane JSON arrays of candidate libraries into
data/libhunt_candidates.jsonl (one row per candidate library, with its lane)."""
import json, subprocess, os, urllib.request

def parse_arr(text):
    a, b = text.find("["), text.rfind("]")
    if a < 0: raise ValueError("no json array")
    return json.loads(text[a:b + 1])

def get_run(rid):
    r = subprocess.run(["nodus", "runs", "get", "--run", rid], capture_output=True, text=True, timeout=60)
    d = json.loads(r.stdout); return d.get("run", d)

def artifact_arr(run):
    for a in run.get("artifacts") or []:
        if a.get("contentType") == "application/json" or a.get("path", "").endswith(".json"):
            r = subprocess.run(["nodus", "runs", "artifact", "--run", run["id"], "--artifact", a["id"]],
                               capture_output=True, text=True, timeout=60)
            url = json.loads(r.stdout).get("url")
            try:
                return parse_arr(urllib.request.urlopen(url).read().decode())
            except Exception:
                continue
    return None

if __name__ == "__main__":
    manifest = [json.loads(l) for l in open("data/manifest_libhunt.jsonl") if "run_id" in json.loads(l)]
    counts, rows, pending = {}, [], []
    for m in manifest:
        try:
            run = get_run(m["run_id"])
        except Exception:
            counts["fetch_err"] = counts.get("fetch_err", 0) + 1; continue
        st = run.get("status"); counts[st] = counts.get(st, 0) + 1
        if st not in ("completed", "failed"):
            pending.append(m["lane"]); continue
        arr = None
        try:
            arr = parse_arr(run.get("finalOutput") or "")
        except Exception:
            arr = artifact_arr(run)
        if not arr:
            counts["no_data"] = counts.get("no_data", 0) + 1
            print(f"  !! {m['lane']}: no parseable array (status={st})")
            continue
        for c in arr:
            c.setdefault("lane", m["lane"])
            rows.append(c)
    with open("data/libhunt_candidates.jsonl", "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print(json.dumps(counts, indent=1))
    print(f"total candidates: {len(rows)}")
    if pending: print("still running:", pending)
