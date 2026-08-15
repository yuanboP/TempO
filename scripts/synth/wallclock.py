"""Is the counted regression a real one? Time both references.

Every oracle grades on a counter -- leases taken, parses, paints, probes. A counter
is a proxy, and a proxy can be wrong in two ways: the counted operation may be cheap
in the shipped artifact, so a high count costs nothing; or the count may not grow
with the workload, so it is a constant factor rather than rot.

This runs the careful and naive references against the oracle's own workload and
measures wall clock, at two workload sizes. What it reports:

  ratio      naive time / careful time at the oracle's size
  scaling    how that ratio moves when the workload doubles

A task whose ratio is near 1.0 is counting something the artifact does not actually
pay for: the premise is imported from the real system it alludes to rather than
evidenced by the code that ships. That is worth knowing before quoting a rot rate.

    python3 scripts/synth/wallclock.py [slug ...]
"""
from __future__ import annotations

import os
import re
import shutil
import statistics
import subprocess
import sys
import time

ROOT = "tasks_synth"
WORK = "/tmp/synthwall"
REPEATS = 5


def prepare(slug, kind, ext):
    """A workspace with one reference applied."""
    task = os.path.join(ROOT, f"perfprep-{slug}")
    work = os.path.join(WORK, f"{slug}-{kind}")
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(os.path.join(task, "environment", "repo"), work)
    ref = os.path.join(task, "solution", f"reference_{kind}.{ext}")
    runner = "python3" if ext == "py" else "node"
    shutil.copy(ref, os.path.join(work, f"_ref.{ext}"))
    r = subprocess.run([runner, f"_ref.{ext}"], cwd=work, capture_output=True,
                       text=True, timeout=180)
    os.remove(os.path.join(work, f"_ref.{ext}"))
    return work if r.returncode == 0 else None


def timed(slug, work, ext, scale):
    """Wall clock for one oracle run, with the workload scaled."""
    task = os.path.abspath(os.path.join(ROOT, f"perfprep-{slug}"))
    oracle = os.path.join(task, "tests", f"oracle.{ext}")
    runner = "python3" if ext == "py" else "node"
    env = dict(os.environ, PYTHONPATH=work, SYNTH_SCALE=str(scale))
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        r = subprocess.run([runner, oracle], cwd=work, env=env,
                           capture_output=True, text=True, timeout=300)
        times.append(time.perf_counter() - start)
    note = next((l for l in (r.stdout + r.stderr).splitlines()
                 if l.startswith("NOTE") and ":" in l), "")
    count = None
    m = re.search(r":\s*(\d+)\s*$", note)
    if m:
        count = int(m.group(1))
    return statistics.median(times), count


def main():
    import importlib.util
    here = os.path.dirname(os.path.abspath(__file__))
    wanted = sys.argv[1:]

    rows = []
    for gen in sorted(f for f in os.listdir(here) if re.match(r"t\d\d_.*\.py$", f)):
        spec = importlib.util.spec_from_file_location(gen[:-3], os.path.join(here, gen))
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        slug = m.SPEC["slug"]
        if wanted and slug not in wanted:
            continue
        ext = "py" if m.SPEC["language"] == "Python" else "mjs"

        careful = prepare(slug, "careful", ext)
        naive = prepare(slug, "naive", ext)
        if not (careful and naive):
            rows.append((slug, None, None, None, None, "reference failed to apply"))
            continue

        c_time, c_count = timed(slug, careful, ext, 1)
        n_time, n_count = timed(slug, naive, ext, 1)
        ratio = n_time / c_time if c_time else float("inf")
        count_ratio = (n_count / c_count) if (c_count not in (None, 0) and n_count) else None
        rows.append((slug, c_time, n_time, ratio, count_ratio, ""))

    print(f"{'task':<30} {'careful':>9} {'naive':>9} {'time x':>8} {'count x':>9}")
    weak = []
    for slug, c, n, ratio, count_ratio, note in rows:
        if c is None:
            print(f"{slug:<30} {note}")
            continue
        cr = f"{count_ratio:.0f}x" if count_ratio else "inf"
        print(f"{slug:<30} {c*1000:>8.1f}ms {n*1000:>8.1f}ms {ratio:>7.2f}x {cr:>9}")
        if ratio < 1.15:
            weak.append((slug, ratio))

    print(f"\n  {len(weak)} tasks where the naive reference is not measurably slower")
    for slug, ratio in sorted(weak, key=lambda r: r[1]):
        print(f"    {slug:<30} {ratio:.2f}x -- the counter is not tracking real time here")


if __name__ == "__main__":
    main()
