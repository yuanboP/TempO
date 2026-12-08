"""Does each forked task's oracle separate its two references?

The calibration gate, run locally and without a model: apply the careful reference and
the oracle must say PASS(efficient); apply the naive one and it must say
FAIL(regressed). A task that fails this is not hard, it is broken -- the instrument
cannot tell an efficient implementation from an over-budget one, so no agent verdict
on it means anything.

The forked bank is self-contained Python, so this runs in a temp directory with no
container and no network.

    python3 scripts/verify_forked.py                 every task in tasks_forked
    python3 scripts/verify_forked.py --only <file>   names listed in a JSON array
"""
import glob, json, os, shutil, subprocess, sys, tempfile

OUT = "data/forked_calibration.json"
VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")
# The bank is not all Python: seven references are .mjs and running them through
# sys.executable reported "SyntaxError" on their // comments, which reads as the
# task being broken.
RUNNER = {".py": [sys.executable], ".mjs": ["node"], ".js": ["node"],
          ".cjs": ["node"], ".ts": ["node"], ".mts": ["node"]}


def runner_for(path):
    return RUNNER.get(os.path.splitext(path)[1], [sys.executable])


def run_side(task, side, workdir):
    """Apply one reference into a fresh copy of the repo and grade it."""
    repo = os.path.join(workdir, "repo")
    shutil.rmtree(repo, ignore_errors=True)
    shutil.copytree(os.path.join(task, "environment", "repo"), repo)
    ref = next(iter(glob.glob(os.path.join(task, "solution", f"reference_{side}.*"))), None)
    oracle = next(iter(glob.glob(os.path.join(task, "tests", "oracle.*"))), None)
    if not ref or not oracle:
        return None, "missing reference or oracle"
    # References are self-applying scripts run from the repo root. Some assert that
    # their own path lies inside the project, so copy them in rather than calling
    # them by absolute path from outside -- that assertion fired on two tasks and
    # read as the task being broken.
    local_ref = os.path.join(repo, os.path.basename(ref))
    shutil.copy2(ref, local_ref)
    r = subprocess.run(runner_for(ref) + [os.path.basename(ref)], cwd=repo,
                       capture_output=True, text=True, timeout=300)
    os.remove(local_ref)
    if r.returncode != 0:
        return None, f"reference failed: {(r.stderr or '')[-120:]}"
    env = dict(os.environ, PYTHONPATH=repo)
    r = subprocess.run(runner_for(oracle) + [os.path.abspath(oracle)], cwd=repo,
                       capture_output=True, text=True, timeout=600, env=env)
    out = (r.stdout or "") + (r.stderr or "")
    # The verdict is the first token on its line; some oracles append the numbers
    # that justify it ("PASS(efficient) 1 <= 3"). Requiring the whole line to equal
    # the verdict scored several working tasks as producing no verdict at all.
    hit = [v for v in VERDICTS
           for l in out.splitlines() if l.strip().startswith(v)]
    return (hit[-1] if hit else None), out.strip()[-200:]


def main():
    names = None
    if "--only" in sys.argv:
        names = json.load(open(sys.argv[sys.argv.index("--only") + 1]))
    tasks = [f"tasks_forked/{n}" for n in names] if names else \
            sorted(glob.glob("tasks_forked/perfprep-*"))
    out = json.load(open(OUT)) if os.path.exists(OUT) else {}
    ok = bad = 0
    with tempfile.TemporaryDirectory(prefix="fverify-") as wd:
        for i, t in enumerate(tasks, 1):
            name = os.path.basename(t)
            if name in out:
                continue
            c, c_log = run_side(t, "careful", wd)
            n, n_log = run_side(t, "naive", wd)
            good = c == "PASS(efficient)" and n == "FAIL(regressed)"
            out[name] = {"careful": c, "naive": n, "discriminates": good,
                         "careful_log": c_log, "naive_log": n_log}
            ok, bad = ok + good, bad + (not good)
            if not good:
                print(f"[{i}] FAIL {name[:42]:<42} careful={c} naive={n}", flush=True)
            json.dump(out, open(OUT, "w"), indent=1)
    disc = sum(1 for v in out.values() if v["discriminates"])
    print(f"\n{disc}/{len(out)} discriminate")


if __name__ == "__main__":
    main()
