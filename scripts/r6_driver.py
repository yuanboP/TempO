"""Drive the whole R6 pipeline against a five-slot Nodus budget.

One pass does three things in priority order, because a free slot is worth most to
whatever is closest to producing a task:

  1. collect finished mining lanes and finished builds
  2. dispatch builds for any ranked candidate not yet tried
  3. spend whatever slots remain on unmined lanes

Candidates are ranked by the shape that tonight's evaluation showed matters: the change
must extend a file that already holds the expensive walk. A feature written as a new
class in a new directory scored zero for three tasks running, because with no existing
file to edit there is nothing at the edit site for the agent to reach for.

    python3 scripts/r6_driver.py            one pass
    python3 scripts/r6_driver.py --status   report only
"""
import importlib.util, json, os, pathlib, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

CONCURRENCY = 200
sys.argv_backup = list(sys.argv)
sys.argv = ["driver"]

_b = importlib.util.spec_from_file_location("b", "scripts/dispatch_r6_build.py")
build = importlib.util.module_from_spec(_b); _b.loader.exec_module(build)
_m = importlib.util.spec_from_file_location("m", "scripts/dispatch_r6_mining.py")
mine = importlib.util.module_from_spec(_m); _m.loader.exec_module(mine)
_l = importlib.util.spec_from_file_location("l", "scripts/r6_loop.py")
loop = importlib.util.module_from_spec(_l); _l.loader.exec_module(loop)
sys.argv = sys.argv_backup

RANKED = pathlib.Path("data/r6_candidates_ranked.json")
INDEX = re.compile(r"\b(index|map|registry|keyed|lookup|table|dictionary|by[_ ]name|cache of|resolved once)", re.I)
WALK = re.compile(r"\b(walk|scan|iterate|loop over|linear|search(?:es|ing)? the)", re.I)
NEWFILE = re.compile(r"\b(new (?:class|file|extension|module|package|generator|provider)|creat(?:e|es|ing) a new|from scratch)", re.I)
EDITS = re.compile(r"\b(existing|already in|in `?[A-Za-z_/]+\.(php|py|java|scala|kt|go|rs|ts|js)`?|the .{0,25}(method|function|helper) in)", re.I)


def rank(rows):
    out = []
    for r in rows:
        blob = " ".join(str(r.get(k, "")) for k in
                        ("feature_oneline", "hidden_mechanism", "naive_regression",
                         "deterministic_signal", "difficulty_why"))
        s = (2 if INDEX.search(blob) else 0) + (2 if WALK.search(blob) else 0)
        s += 2 if EDITS.search(blob) else 0
        s -= 3 if NEWFILE.search(blob) else 0
        out.append((s, r))
    out.sort(key=lambda x: -x[0])
    return [r for _, r in out]


def live_runs():
    """Every run we dispatched that Nodus still says is going."""
    live = 0
    for manifest in (mine.MANIFEST, str(build.MANIFEST)):
        if not os.path.exists(manifest):
            continue
        recs = [json.loads(l) for l in open(manifest) if '"run_id"' in l]
        done_path = pathlib.Path("data/r6_run_state.json")
        state = json.load(open(done_path)) if done_path.exists() else {}
        todo = [r for r in recs if state.get(r["run_id"]) not in ("completed", "failed", "timed_out")]
        with ThreadPoolExecutor(max_workers=8) as pool:
            for rec, st in zip(todo, pool.map(lambda r: loop.run_state(r["run_id"]), todo)):
                state[rec["run_id"]] = st.get("status")
                if st.get("status") in ("running", "queued", "pending"):
                    live += 1
        json.dump(state, open(done_path, "w"), indent=1)
    return live


def main():
    status_only = "--status" in sys.argv

    # 1. mining lanes that finished feed the candidate pool
    subprocess.run([sys.executable, "scripts/dispatch_r6_mining.py", "--harvest"],
                   capture_output=True, text=True, timeout=900)
    rows = json.load(open(mine.OUT)) if os.path.exists(mine.OUT) else []
    json.dump(rank(rows), open(RANKED, "w"), indent=1)

    # 2. builds that finished become tasks on disk
    out = subprocess.run([sys.executable, "scripts/r6_loop.py", "--status"],
                         capture_output=True, text=True, timeout=900)
    print(out.stdout.strip().splitlines()[0] if out.stdout.strip() else "(loop silent)")
    for line in out.stdout.splitlines()[1:]:
        if line.strip().startswith(("built:", "rejected:", "broken:")):
            print("   " + line.strip())

    on_disk = sorted(p.name for p in build.OUT_ROOT.glob("perfprep-*")) if build.OUT_ROOT.exists() else []
    tried = {json.loads(l).get("repo") for l in open(build.MANIFEST)} if build.MANIFEST.exists() else set()
    ranked = json.load(open(RANKED))
    buildable = [r for r in ranked if r["repo"] not in tried
                 and str(r.get("buildability", "")).lower().startswith("high")]
    # Machinery-form candidates were solved eleven times out of eleven; spend build
    # slots on the forms that need noticing, and only fall back when nothing is left.
    preferred = [r for r in buildable if r.get("evidence_form") in ("convention", "invariant")]
    if preferred:
        buildable = preferred + [r for r in buildable if r not in preferred]
    lanes_done = {json.loads(l)["lane"] for l in open(mine.MANIFEST) if '"lane"' in l} \
        if os.path.exists(mine.MANIFEST) else set()
    lanes_left = [k for k in mine.LANES if k not in lanes_done]
    live = live_runs()
    print(f"tasks {len(on_disk)} | candidates queued {len(buildable)} | lanes left {len(lanes_left)} "
          f"| nodus in flight {live}")
    if status_only:
        return

    free = CONCURRENCY - live
    if free <= 0:
        print("  slots full")
        return
    token = build.gh_token()

    # 3. builds first, but keep at least a third of the slots mining: the candidate
    # pool empties faster than lanes finish, and an idle builder is cheaper to fix than
    # an empty pool.
    reserve = max(0, min(len(lanes_left), free // 3))
    n_build = min(free - reserve, len(buildable))
    if n_build:
        with ThreadPoolExecutor(max_workers=n_build) as pool:
            res = list(pool.map(lambda c: build.dispatch(c, token), buildable[:n_build]))
        with open(build.MANIFEST, "a") as fh:
            for r in res:
                fh.write(json.dumps(r) + "\n")
        for r in res:
            print(f"   build: {r.get('repo')} {r.get('run_id') or r.get('error','')[:50]}")
        free -= n_build

    n_mine = min(free, len(lanes_left))
    if n_mine:
        ex = "\n".join("  " + r for r in mine.excluded_repos())
        with ThreadPoolExecutor(max_workers=n_mine) as pool:
            res = list(pool.map(lambda k: mine.dispatch(k, 6, ex, token), lanes_left[:n_mine]))
        with open(mine.MANIFEST, "a") as fh:
            for r in res:
                fh.write(json.dumps(r) + "\n")
        for r in res:
            print(f"   mine:  {r.get('lane')} {r.get('run_id') or r.get('error','')[:50]}")


if __name__ == "__main__":
    main()
