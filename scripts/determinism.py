"""Is the counted event reproducible where wall-clock is not?

A reviewer can reasonably ask why the oracle counts events instead of timing the
code. The answer has to be measured, not asserted: run the same oracle on the
same applied reference several times on the same machine and compare the spread
of the counted number against the spread of the wall time it took to produce it.

The forked bank runs with no container and no network, so this is the cheapest
place to measure it -- and it is the same oracle design the mined bank uses.

A count that never moves while the wall time of the identical run moves by tens
of percent is the whole argument for the instrument: the budget is a property of
the patch, and the clock is a property of the machine that day.

    python3 scripts/determinism.py            20 tasks x 5 repeats
    python3 scripts/determinism.py 8 3        fewer, for a smoke
"""
import glob, hashlib, json, os, re, shutil, statistics, subprocess, sys, tempfile, time

OUT = "data/determinism.json"
# Parsing the metric out of the oracle's own wording was the first attempt and it
# was wrong: the bank writes the number four different ways ("count=N
# threshold=M", "<label>: N (threshold: M)", "observed=N threshold=M", "...
# (threshold M)"), so a keyword regex scored most tasks as "no count found" and
# the summary read as instability. Comparing the whole output byte for byte needs
# no convention and is the stronger claim: if the oracle says exactly the same
# thing every time, the quantity it grades on did not move.
METRIC = re.compile(r"^.*threshold.*$", re.I | re.M)
# Test runners print their own elapsed time ("Ran 23 tests in 0.002s"), which is
# the very quantity this instrument refuses to grade on. It is reported
# separately rather than counted as instability: a run whose only variation is
# that line graded on an unchanged number.
ELAPSED = re.compile(r"in \d+\.\d+\s*(?:s|ms|sec|seconds)\b|\b\d+\.\d+\s*(?:ms|s)\b", re.I)
RUNNER = {".py": [sys.executable], ".mjs": ["node"], ".js": ["node"],
          ".cjs": ["node"], ".ts": ["node"], ".mts": ["node"]}


def runner_for(p):
    return RUNNER.get(os.path.splitext(p)[1], [sys.executable])


def prepare(task, workdir):
    """Apply the careful reference once; the repeats then share one tree."""
    repo = os.path.join(workdir, "repo")
    shutil.rmtree(repo, ignore_errors=True)
    shutil.copytree(os.path.join(task, "environment", "repo"), repo)
    ref = next(iter(glob.glob(os.path.join(task, "solution", "reference_careful.*"))), None)
    oracle = next(iter(glob.glob(os.path.join(task, "tests", "oracle.*"))), None)
    if not ref or not oracle:
        return None, None
    local = os.path.join(repo, os.path.basename(ref))
    shutil.copy2(ref, local)
    r = subprocess.run(runner_for(ref) + [os.path.basename(ref)], cwd=repo,
                       capture_output=True, text=True, timeout=300)
    os.remove(local)
    return (repo, oracle) if r.returncode == 0 else (None, None)


def one_run(repo, oracle):
    env = dict(os.environ, PYTHONPATH=repo)
    t0 = time.perf_counter()
    r = subprocess.run(runner_for(oracle) + [os.path.abspath(oracle)], cwd=repo,
                       capture_output=True, text=True, timeout=600, env=env)
    wall = time.perf_counter() - t0
    out = (r.stdout or "") + (r.stderr or "")
    return out, wall


def cv(xs):
    m = statistics.mean(xs)
    return round(statistics.stdev(xs) / m, 4) if len(xs) > 1 and m else 0.0


def main():
    ntask = int(sys.argv[1]) if len(sys.argv) > 1 else 20
    reps = int(sys.argv[2]) if len(sys.argv) > 2 else 5
    tasks = sorted(glob.glob("tasks_forked/perfprep-*"))[:ntask]
    rows = {}
    with tempfile.TemporaryDirectory(prefix="determinism-") as wd:
        for i, t in enumerate(tasks, 1):
            name = os.path.basename(t)
            repo, oracle = prepare(t, wd)
            if not repo:
                rows[name] = {"error": "reference did not apply"}
                print(f"[{i}/{len(tasks)}] skip {name[:44]}", flush=True)
                continue
            outs, walls = [], []
            for _ in range(reps):
                o, w = one_run(repo, oracle)
                outs.append(o)
                walls.append(w)
            digests = {hashlib.sha256(o.encode()).hexdigest()[:12] for o in outs}
            scrubbed = {hashlib.sha256(ELAPSED.sub("<t>", o).encode()).hexdigest()[:12]
                        for o in outs}
            metric = sorted({l.strip() for o in outs for l in METRIC.findall(o)})
            rows[name] = {
                "reps": reps,
                "identical_output": len(digests) == 1,
                "identical_ignoring_elapsed": len(scrubbed) == 1,
                "metric_lines_stable": len(metric) <= 1,
                "metric_lines": metric,
                "wall_s": [round(w, 3) for w in walls],
                "wall_cv": cv(walls),
                "wall_spread_pct": round(100 * (max(walls) - min(walls)) / min(walls), 1)
                                   if min(walls) else None,
            }
            print(f"[{i}/{len(tasks)}] identical="
                  f"{str(rows[name]['identical_output']):<5} "
                  f"wall_cv={rows[name]['wall_cv']:<7} "
                  f"spread={rows[name]['wall_spread_pct']}%  {name[:40]}", flush=True)
            json.dump(rows, open(OUT, "w"), indent=1)

    graded = [r for r in rows.values() if "wall_cv" in r]
    ident = [r for r in graded if r["identical_output"]]
    scrub = [r for r in graded if r["identical_ignoring_elapsed"]]
    stable = [r for r in graded if r["metric_lines_stable"]]
    print(f"\n{len(graded)} tasks x {reps} repeats")
    print(f"  identical output ................ {len(ident)}/{len(graded)}")
    print(f"  identical once the runner's own elapsed line is scrubbed "
          f"{len(scrub)}/{len(graded)}")
    print(f"  graded metric line unchanged .... {len(stable)}/{len(graded)}")
    print(f"  wall clock on those same runs ... median CV "
          f"{statistics.median(r['wall_cv'] for r in graded):.3f}, "
          f"max spread {max(r['wall_spread_pct'] for r in graded):.0f}%")


if __name__ == "__main__":
    main()
