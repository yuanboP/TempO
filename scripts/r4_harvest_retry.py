"""One cycle: check all R4 build runs; materialize completed-with-files; collect repos whose
run failed (Modal infra) or produced no files; re-dispatch those repos. Idempotent — run in a loop.
Usage: python3 scripts/r4_harvest_retry.py
"""
import json, os, subprocess, urllib.request, collections, sys
sys.path.insert(0, "scripts")

MANIFEST = "data/manifest_r4_build.jsonl"
OUT = "tasks_r4"
os.makedirs(OUT, exist_ok=True)

def latest_run_per_repo():
    runs = {}
    for l in open(MANIFEST):
        try: r = json.loads(l)
        except Exception: continue
        if r.get("run_id"): runs[r["repo"]] = r  # last wins
    return runs

def get_run(rid):
    r = subprocess.run(["nodus","runs","get","--run",rid], capture_output=True, text=True, timeout=60)
    return json.loads(r.stdout)["run"]

def _has_stub(j):
    for v in (j.get("files") or {}).values():
        if "saved in the named artifact" in str(v) or (isinstance(v, str) and len(v) < 40 and "artifact" in v.lower()):
            return True
    return False

def fetch_json(run, rid):
    # PREFER the artifact JSON (full inline content); finalOutput is often stubbed.
    for a in [x for x in run.get("artifacts",[]) if x["path"].endswith(".json")]:
        try:
            rr = subprocess.run(["nodus","runs","artifact","--run",rid,"--artifact",a["id"]],
                                capture_output=True, text=True, timeout=60)
            url = json.loads(rr.stdout).get("url") or json.loads(rr.stdout).get("downloadUrl")
            j = json.loads(urllib.request.urlopen(url).read())
            if j.get("files") and not _has_stub(j):
                return j
        except Exception: continue
    try:
        j = json.loads(run.get("finalOutput") or "")
        if j.get("files") and not _has_stub(j): return j
    except Exception: pass
    return None

def materialize(j):
    name = j.get("task_name") or ""
    if not name.startswith("perfprep-"): name = "perfprep-" + (name or "unknown")
    files = j.get("files") or {}
    if not files: return None
    d = os.path.join(OUT, name)
    if os.path.isdir(d): return name  # already materialized
    for rel, content in files.items():
        if not content: continue
        p = os.path.join(d, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(content if isinstance(content, str) else json.dumps(content))
        if rel.endswith(".sh"): os.chmod(p, 0o755)
    return name

runs = latest_run_per_repo()
materialized = set(os.path.basename(d) for d in os.listdir(OUT)) if os.path.isdir(OUT) else set()
done_ok, retry_repos, pending, buildno = [], [], 0, 0
st_counter = collections.Counter()
for repo, rec in runs.items():
    run = get_run(rec["run_id"]); st_counter[run["status"]] += 1
    if run["status"] == "running" or run["status"] == "queued":
        pending += 1; continue
    if run["status"] == "failed":
        retry_repos.append(repo); continue
    j = fetch_json(run, rec["run_id"])
    if not j:
        retry_repos.append(repo); continue
    if str(j.get("buildable","")).lower().startswith("no"):
        buildno += 1; continue
    name = materialize(j)
    if name: done_ok.append(name)
    else: retry_repos.append(repo)

print(f"statuses: {dict(st_counter)}")
print(f"materialized total: {len(set(os.listdir(OUT)))}  new-ok: {len(done_ok)}  buildable-no: {buildno}  pending: {pending}")
print(f"to-retry (infra fail / no files): {len(retry_repos)}")

# re-dispatch retries (fresh runs appended to manifest)
if retry_repos and "--no-retry" not in sys.argv:
    import dispatch_r4_build as b
    queue = {c["repo"]: c for c in json.load(open("data/r4_build_queue.json"))}
    todo = [queue[r] for r in retry_repos if r in queue]
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=20) as ex:
        res = list(ex.map(b.dispatch, todo))
    with open(MANIFEST, "a") as f:
        for r in res: f.write(json.dumps(r)+"\n")
    print(f"re-dispatched {sum(1 for r in res if r['run_id'])}/{len(todo)} retries")
