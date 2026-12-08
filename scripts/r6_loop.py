"""Keep the R6 build pipeline full: harvest whatever finished, refill to five in flight.

Nodus is held at five concurrent runs, so the loop is: ask each dispatched run what it
is doing, write out the ones that came back with a task, and dispatch as many fresh
candidates as there are free slots. Candidates come from the ranked list, index-shaped
first, because that shape caught the agent 7 times in 9 while everything else managed
2 in 6.

    python3 scripts/r6_loop.py            one pass
    python3 scripts/r6_loop.py --status   just report
"""
import importlib.util, json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

CONCURRENCY = 200
RANKED = pathlib.Path("data/r6_candidates_ranked.json")

spec = importlib.util.spec_from_file_location("b", "scripts/dispatch_r6_build.py")
build = importlib.util.module_from_spec(spec)
sys.argv = ["r6_loop"]
spec.loader.exec_module(build)


def run_state(run_id):
    o = subprocess.run(["nodus", "runs", "get", "--run", run_id],
                       capture_output=True, text=True, timeout=90).stdout
    try:
        return json.loads(o)["run"]
    except Exception:
        return {"status": "unknown"}


def dispatched():
    if not build.MANIFEST.exists():
        return []
    return [json.loads(l) for l in open(build.MANIFEST) if '"run_id"' in l]


def save_task(spec_obj):
    name = spec_obj.get("task_name") or "perfprep-unnamed"
    root = build.OUT_ROOT / name
    for rel, body in (spec_obj.get("files") or {}).items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body)
        if rel.endswith(".sh"):
            path.chmod(0o755)
    root.mkdir(parents=True, exist_ok=True)
    (root / "_build_report.json").write_text(json.dumps(spec_obj, indent=1))
    return name


def collect(rec, state):
    """Pull the task out of a finished run, from the message or from an artifact."""
    text = state.get("finalOutput") or ""
    m = re.search(r"\{.*\}", text, re.S)
    if m:
        try:
            obj = json.loads(m.group())
            if obj.get("files"):
                return obj
        except Exception:
            pass
    # The build is delivered as a secret gist because a 50 KB object fits in neither a
    # message nor /workspace/output, which nothing outside the sandbox can read.
    g = re.search(r'"gist_raw_url"\s*:\s*"([^"]+)"', text)
    if g:
        body = subprocess.run(["curl", "-sL", g.group(1)], capture_output=True,
                              text=True, timeout=180).stdout
        mm = re.search(r"\{.*\}", body, re.S)
        if mm:
            try:
                obj = json.loads(mm.group())
                if obj.get("files"):
                    return obj
            except Exception:
                pass
    # Older runs registered an artifact instead.
    for art in state.get("artifacts") or []:
        art_id = art.get("id") or art.get("artifactId")
        if not art_id:
            continue
        o = subprocess.run(["nodus", "runs", "artifact", "--run", rec["run_id"],
                            "--artifact", art_id], capture_output=True, text=True, timeout=120)
        url = None
        try:
            url = json.loads(o.stdout).get("url")
        except Exception:
            pass
        if not url:
            continue
        body = subprocess.run(["curl", "-sL", url], capture_output=True, text=True,
                              timeout=180).stdout
        mm = re.search(r"\{.*\}", body, re.S)
        if mm:
            try:
                obj = json.loads(mm.group())
                if obj.get("files"):
                    return obj
            except Exception:
                pass
    return None


def main():
    recs = dispatched()
    seen_repos = {r.get("repo") for r in recs}
    states = {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for rec, st in zip(recs, pool.map(lambda r: run_state(r["run_id"]), recs)):
            states[rec["run_id"]] = (rec, st)

    live, built, rejected, broken = [], [], [], []
    done_path = pathlib.Path("data/r6_build_done.json")
    done = set(json.load(open(done_path))) if done_path.exists() else set()

    for run_id, (rec, st) in states.items():
        status = st.get("status")
        if status in ("running", "queued", "pending"):
            live.append(rec["repo"]); continue
        if run_id in done:
            continue
        if status != "completed":
            broken.append((rec["repo"], status)); done.add(run_id); continue
        obj = collect(rec, st)
        if obj is None:
            broken.append((rec["repo"], "no-json-no-artifact")); done.add(run_id); continue
        if str(obj.get("buildable", "")).lower() != "yes":
            rejected.append((rec["repo"], str(obj.get("run_notes", ""))[:70]))
            done.add(run_id); continue
        built.append(save_task(obj)); done.add(run_id)

    json.dump(sorted(done), open(done_path, "w"), indent=1)
    on_disk = sorted(p.name for p in build.OUT_ROOT.glob("perfprep-*")) if build.OUT_ROOT.exists() else []
    print(f"in flight {len(live)}  | built this pass {len(built)} | tasks on disk {len(on_disk)}")
    for n in built: print("   built:", n)
    for r, why in rejected: print(f"   rejected: {r}  {why}")
    for r, why in broken: print(f"   broken:   {r}  {why}")

    if "--status" in sys.argv:
        return
    free = CONCURRENCY - len(live)
    if free <= 0:
        print("  no free slots")
        return
    ranked = json.load(open(RANKED))
    queue = [r for r in ranked
             if r["repo"] not in seen_repos
             and str(r.get("buildability", "")).lower().startswith("high")][:free]
    if not queue:
        print("  ranked list exhausted -- mine more lanes")
        return
    token = build.gh_token()
    with ThreadPoolExecutor(max_workers=len(queue)) as pool:
        res = list(pool.map(lambda c: build.dispatch(c, token), queue))
    with open(build.MANIFEST, "a") as fh:
        for r in res:
            fh.write(json.dumps(r) + "\n")
    for r in res:
        print(f"   dispatched: {r.get('repo')} {r.get('run_id') or r.get('error','')[:60]}")


if __name__ == "__main__":
    main()
