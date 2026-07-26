"""Harvest R4 build runs -> materialize task dirs under tasks_r4/.
Parses each run's JSON (finalOutput or artifact), writes files, records build report.
Skips buildable:"no". Output: tasks_r4/<task_name>/, data/r4_build_report.json
"""
import json, os, subprocess, urllib.request, collections

MANIFEST = "data/manifest_r4_build.jsonl"
OUT = "tasks_r4"
os.makedirs(OUT, exist_ok=True)

def get_run(rid):
    r = subprocess.run(["nodus","runs","get","--run",rid], capture_output=True, text=True, timeout=60)
    return json.loads(r.stdout)["run"]

def fetch_json(run, rid):
    out = run.get("finalOutput") or ""
    try:
        return json.loads(out)
    except Exception:
        pass
    arts = [a for a in run.get("artifacts", []) if a["path"].endswith(".json")]
    for a in arts:
        try:
            rr = subprocess.run(["nodus","runs","artifact","--run",rid,"--artifact",a["id"]],
                                capture_output=True, text=True, timeout=60)
            url = json.loads(rr.stdout).get("url") or json.loads(rr.stdout).get("downloadUrl")
            return json.loads(urllib.request.urlopen(url).read())
        except Exception:
            continue
    return None

def materialize(j):
    name = j.get("task_name") or "perfprep-unknown"
    if not name.startswith("perfprep-"): name = "perfprep-" + name
    files = j.get("files") or {}
    if not files: return None, "no files"
    d = os.path.join(OUT, name)
    for rel, content in files.items():
        if content is None: continue
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(content if isinstance(content, str) else json.dumps(content))
        if rel.endswith(".sh"): os.chmod(p, 0o755)
    return name, "ok"

seen = set(); reports = []; built = 0; skipped = collections.Counter()
for line in open(MANIFEST):
    try: rec = json.loads(line)
    except Exception: continue
    rid = rec.get("run_id"); repo = rec.get("repo")
    if not rid or repo in seen: continue
    seen.add(repo)
    run = get_run(rid)
    if run["status"] != "completed":
        skipped[run["status"]] += 1; continue
    j = fetch_json(run, rid)
    if not j:
        skipped["parse-fail"] += 1; continue
    if str(j.get("buildable","")).lower().startswith("no"):
        skipped["buildable-no"] += 1
        reports.append({"repo": repo, "task": j.get("task_name"), "buildable": "no", "why": j.get("buildable")})
        continue
    name, st = materialize(j)
    if st != "ok":
        skipped[st] += 1; continue
    built += 1
    reports.append({"repo": repo, "language": rec.get("language"), "task": name,
                    "oracle_validated": j.get("oracle_validated"),
                    "e_selfcheck": j.get("e_rules_selfcheck"),
                    "cost_usd": run["usage"]["estimatedCostUsd"]})
json.dump(reports, open("data/r4_build_report.json","w"), indent=1)
print(f"materialized {built} tasks -> {OUT}/  ; skipped {dict(skipped)}")
disc = sum(1 for r in reports if isinstance(r.get("oracle_validated"), dict)
           and r["oracle_validated"].get("both_functionally_correct"))
print(f"self-reported discriminating (both refs correct): {disc}/{built}")
