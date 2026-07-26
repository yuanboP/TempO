"""Poll classify runs; collect per-command records into data/cmd_records.jsonl."""
import json, subprocess, os, urllib.request

def parse_blob(text):
    a, b = text.find("{"), text.rfind("}")
    if a < 0: raise ValueError("no json")
    return json.loads(text[a:b + 1])

def get_run(rid):
    r = subprocess.run(["nodus", "runs", "get", "--run", rid], capture_output=True, text=True, timeout=60)
    d = json.loads(r.stdout); return d.get("run", d)

def artifact_json(run):
    for a in run.get("artifacts") or []:
        if a.get("contentType") == "application/json" or a.get("path", "").endswith(".json"):
            r = subprocess.run(["nodus", "runs", "artifact", "--run", run["id"], "--artifact", a["id"]],
                               capture_output=True, text=True, timeout=60)
            url = json.loads(r.stdout).get("url")
            d = parse_blob(urllib.request.urlopen(url).read().decode())
            if "commands" in d: return d
    return None

if __name__ == "__main__":
    manifest = [json.loads(l) for l in open("data/manifest_classify.jsonl") if "run_id" in json.loads(l)]
    harvested = set()
    if os.path.exists("data/cmd_records.jsonl"):
        harvested = {json.loads(l)["run_id"] for l in open("data/cmd_records.jsonl")}
    counts = {}
    with open("data/cmd_records.jsonl", "a") as rf:
        for m in manifest:
            if m["run_id"] in harvested:
                counts["done_before"] = counts.get("done_before", 0) + 1; continue
            try:
                run = get_run(m["run_id"])
            except Exception:
                counts["fetch_err"] = counts.get("fetch_err", 0) + 1; continue
            st = run.get("status"); counts[st] = counts.get(st, 0) + 1
            if st not in ("completed", "failed"): continue
            rec = {"run_id": m["run_id"], "submission": m["submission"]}
            out = run.get("finalOutput") or ""
            try:
                d = parse_blob(out)
                if "commands" not in d: raise ValueError("no commands")
                rec["data"] = d
            except Exception:
                try: rec["data"] = artifact_json(run)
                except Exception: rec["data"] = None
                if not rec["data"]: rec["raw"] = out[-500:]
            rf.write(json.dumps(rec) + "\n")
    print(json.dumps(counts, indent=1))
