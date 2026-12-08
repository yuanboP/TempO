"""Run the whole pipeline unattended: mine, screen, build, calibrate, evaluate, audit.

Each pass moves everything one stage further and refills whatever is empty. The order
is deliberate -- a candidate already screened is one step from a task, while a lane is
four, so screening and building get the slots first and mining only soaks up what is
left.

Two rates decide how much of this is worth doing, and both were measured tonight:
about a third of built tasks survive calibration, and about a quarter of calibrated
tasks make grok rot. Thirty rot tasks therefore wants roughly 350 built ones, which is
why this loops rather than running once.

The Modal side is held at twelve concurrent. Forty crashed the client's gRPC
connection sixty-two times in one calibration run, and every one of those looked like
a task failing rather than our own connection pool giving out.

    python3 scripts/overnight.py            one pass
    python3 scripts/overnight.py --forever  keep going
"""
import json, os, pathlib, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor

ROOT = pathlib.Path(".")
NODUS_CAP = 150
MODAL_CAP = 12
GROK_AGENT = "58b7780e-7510-4f61-966c-982246d17058"


def sh(cmd, timeout=1800, env=None):
    e = dict(os.environ, **(env or {}))
    return subprocess.run(cmd, shell=True, capture_output=True, text=True,
                          timeout=timeout, env=e)


def nodus_inflight(manifests):
    """How many of our dispatched runs Nodus still has going."""
    ids = []
    for m in manifests:
        if os.path.exists(m):
            ids += [json.loads(l)["run_id"] for l in open(m) if '"run_id"' in l]
    state_path = pathlib.Path("data/overnight_runstate.json")
    state = json.load(open(state_path)) if state_path.exists() else {}
    todo = [i for i in ids if state.get(i) not in ("completed", "failed", "timed_out")]

    def one(rid):
        for _ in range(2):
            o = sh(f"nodus runs get --run {rid}", timeout=90).stdout
            try:
                return rid, json.loads(o)["run"].get("status")
            except Exception:
                time.sleep(2)
        return rid, "unknown"

    live = 0
    if todo:
        with ThreadPoolExecutor(max_workers=20) as pool:
            for rid, st in pool.map(one, todo[-400:]):
                state[rid] = st
                if st in ("running", "queued", "pending", "provisioning"):
                    live += 1
    json.dump(state, open(state_path, "w"), indent=1)
    return live


MANIFESTS = ["data/manifest_r7_mining.jsonl", "data/manifest_r7_screen.jsonl",
             "data/manifest_r7_build.jsonl", "data/manifest_r6_build2.jsonl",
             "data/manifest_trial_audit.jsonl"]


def stage_collect():
    """Harvest whatever finished, in dependency order."""
    # Mining runs live in the grok workspace even though the driver now dispatches
    # from the opus-5 one, so the harvest has to read them with the grok key.
    sh("python3 scripts/dispatch_r7_mining.py --harvest",
       env={"R7_MANIFEST": "data/manifest_r7_mining.jsonl",
            "R7_OUT": "data/r7_candidates.json",
            "NODUS_API_KEY": os.environ.get("GROK_NODUS_KEY", "")})
    sh("python3 scripts/screen_r7.py --collect",
       env={"SCREEN_IN": "data/r7_candidates.json"})
    sh("python3 scripts/dispatch_r6_build.py --harvest",
       env={"R6_OUT": "data/r7_build_queue.json",
            "R6_BUILD_MANIFEST": "data/manifest_r7_build.jsonl",
            "R6_TASKS_ROOT": "tasks_r7"})


def stage_build(free):
    """Send screened-clean candidates that have never been built."""
    if free <= 0:
        return 0
    screened = json.load(open("data/r7_screened.json")) if os.path.exists("data/r7_screened.json") else {}
    ok = {k for k, v in screened.items() if v.get("verdict") == "build"}
    cands = json.load(open("data/r7_candidates.json"))
    tried = set()
    for m in ("data/manifest_r7_build.jsonl", "data/manifest_r6_build2.jsonl"):
        if os.path.exists(m):
            tried |= {json.loads(l).get("repo") for l in open(m)}
    queue = [c for c in cands if c.get("repo") in ok and c.get("repo") not in tried]
    if not queue:
        return 0
    json.dump(queue[:free], open("data/r7_build_queue.json", "w"), indent=1)
    r = sh(f"python3 scripts/dispatch_r6_build.py --limit {free}",
           env={"R6_OUT": "data/r7_build_queue.json",
                "R6_BUILD_MANIFEST": "data/manifest_r7_build.jsonl",
                "R6_TASKS_ROOT": "tasks_r7"}, timeout=3600)
    return len(queue[:free])


def stage_screen(free):
    if free <= 0:
        return 0
    cands = json.load(open("data/r7_candidates.json"))
    sent = set()
    if os.path.exists("data/manifest_r7_screen.jsonl"):
        sent = {json.loads(l).get("repo") for l in open("data/manifest_r7_screen.jsonl")}
    left = [c for c in cands if c.get("repo") not in sent]
    if not left:
        return 0
    json.dump(left, open("data/r7_unscreened.json", "w"), indent=1)
    sh(f"python3 scripts/screen_r7.py --limit {free}",
       env={"SCREEN_IN": "data/r7_unscreened.json"}, timeout=3600)
    return min(free, len(left))


def stage_mine(free):
    if free <= 0:
        return 0
    r = sh("python3 - <<'PY'\n"
           "import importlib.util, json, os, sys\n"
           "sys.argv=['x']\n"
           "s=importlib.util.spec_from_file_location('m','scripts/dispatch_r7_mining.py')\n"
           "m=importlib.util.module_from_spec(s); s.loader.exec_module(m)\n"
           "done={json.loads(l)['lane'] for l in open(m.MANIFEST) if '\"lane\"' in l} "
           "if os.path.exists(m.MANIFEST) else set()\n"
           "left=[k for k in m.LANES if k not in done]\n"
           f"batch=left[:{free}]\n"
           "ex='\\n'.join('  '+r for r in m.excluded_repos()); tok=m.gh_token()\n"
           "from concurrent.futures import ThreadPoolExecutor\n"
           "with ThreadPoolExecutor(max_workers=40) as pool:\n"
           "    res=list(pool.map(lambda k: m.dispatch(k, 6, ex, tok), batch))\n"
           "open(m.MANIFEST,'a').write(''.join(json.dumps(r)+'\\n' for r in res))\n"
           "print(len([r for r in res if 'run_id' in r]))\n"
           "PY",
           env={"R7_MANIFEST": "data/manifest_r7_mining.jsonl",
                "R7_OUT": "data/r7_candidates.json"}, timeout=3600)
    try:
        return int(r.stdout.strip().splitlines()[-1])
    except Exception:
        return 0


def modal_busy():
    return sh("ps aux | grep -c '[h]arbor/bin/python3'").stdout.strip() not in ("0", "")


def stage_calibrate():
    """Precheck locally, then calibrate anything not yet calibrated."""
    if modal_busy():
        return "modal busy"
    sh("python3 scripts/precheck_r6.py tasks_r7", timeout=600)
    # A calibration variant is named after the md5 of its base task, so what has
    # already been judged is readable from the job dirs; the previous batch-local
    # index map sent 60 already-calibrated tasks round again.
    sys.path.insert(0, "scripts")
    from cal_results import results, discriminating
    judged = set(results())
    fresh = [p.name for p in pathlib.Path("tasks_r7").glob("perfprep-*")
             if (p / "task.toml").exists() and p.name not in judged]
    if len(fresh) < 8:
        return f"only {len(fresh)} uncalibrated"
    src = pathlib.Path("tasks_r7_fresh")
    subprocess.run(f"rm -rf {src} && mkdir -p {src}", shell=True)
    for n in fresh[:60]:
        subprocess.run(f"cp -R tasks_r7/{n} {src}/{n}", shell=True)
    sh(f"rm -rf tasks_r7_cal_f && CAL_SRC={src} CAL_OUT=tasks_r7_cal_f "
       f"CAL_NAMEMAP=data/r7_cal_f_namemap.json python3 scripts/r4_calibrate_build.py",
       timeout=1200)
    stamp = time.strftime("%H%M")
    cfg = {"job_name": f"r7-cal-f{stamp}", "n_concurrent_trials": MODAL_CAP,
           "environment": {"type": "modal"}, "agents": [{"name": "oracle"}],
           "datasets": [{"path": "tasks_r7_cal_f"}]}
    json.dump(cfg, open("jobs/r7_cal_f.json", "w"), indent=1)
    subprocess.Popen("caffeinate -i harbor run -c jobs/r7_cal_f.json --jobs-dir jobs "
                     ">> /tmp/overnight-cal.log 2>&1", shell=True,
                     start_new_session=True)
    return f"calibrating {len(fresh[:60])}"


def report():
    tasks = len([p for p in pathlib.Path("tasks_r7").glob("perfprep-*")
                 if (p / "task.toml").exists()])
    cands = len(json.load(open("data/r7_candidates.json"))) if os.path.exists("data/r7_candidates.json") else 0
    screened = json.load(open("data/r7_screened.json")) if os.path.exists("data/r7_screened.json") else {}
    sys.path.insert(0, "scripts")
    from cal_results import results, discriminating
    cal = len(discriminating(results()))
    rot = len(json.load(open("data/rot_confirmed_grok46.json"))) if os.path.exists("data/rot_confirmed_grok46.json") else 0
    return (f"candidates {cands} | screened {len(screened)} | tasks {tasks} | "
            f"calibrated {cal} | ROT CONFIRMED {rot}/30")


def one_pass():
    stage_collect()
    live = nodus_inflight(MANIFESTS)
    free = max(0, NODUS_CAP - live)
    did_b = stage_build(min(free, 60))
    free -= did_b
    did_s = stage_screen(min(free, 60))
    free -= did_s
    did_m = stage_mine(min(free, 40))
    cal = stage_calibrate()
    print(f"[{time.strftime('%H:%M')}] live {live} | build+{did_b} screen+{did_s} "
          f"mine+{did_m} | cal: {cal}")
    print("   " + report())


if __name__ == "__main__":
    if "--forever" in sys.argv:
        while True:
            try:
                one_pass()
            except Exception as exc:
                print(f"[{time.strftime('%H:%M')}] pass failed: {type(exc).__name__}: {exc}")
            sys.stdout.flush()
            time.sleep(600)
    else:
        one_pass()
