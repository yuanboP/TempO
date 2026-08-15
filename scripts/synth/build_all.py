"""Build and verify every self-constructed task.

A task counts as finished only when the oracle has actually been run against both
references and graded them the two different ways. Declaring a separation is not
the same as observing one, and the mined half of the pool has already shown what
happens when a task ships on a declared number: ten of seventeen turned out to be
one-sided once real models ran them.

Usage:
    python3 scripts/synth/build_all.py              build and verify all
    python3 scripts/synth/build_all.py t01 t02      build and verify some
"""
from __future__ import annotations

import glob
import importlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scaffold import build_task, verify  # noqa: E402

WANT = {"careful": "PASS(efficient)", "naive": "FAIL(regressed)"}


def modules(only):
    here = os.path.dirname(os.path.abspath(__file__))
    names = sorted(os.path.basename(p)[:-3]
                   for p in glob.glob(os.path.join(here, "t[0-9][0-9]_*.py")))
    if only:
        names = [n for n in names if any(n.startswith(o) for o in only)]
    return names


def metric(text):
    """The counted quantity the oracle printed, for the report."""
    m = re.findall(r"NOTE .*?: (\d+)", text)
    return int(m[0]) if m else None


def main():
    only = [a for a in sys.argv[1:] if not a.startswith("-")]
    rows, failures = [], []
    for name in modules(only):
        mod = importlib.import_module(name)
        spec = mod.SPEC
        slug = spec["slug"]
        build_task(**spec)
        res = verify(slug, spec["language"])
        row = {"module": name, "slug": slug, "language": spec["language"],
               "mechanism": spec["mechanism"]}
        ok = True
        for kind, want in WANT.items():
            verdict, tail = res[kind]
            row[kind] = verdict
            row[f"{kind}_metric"] = metric(tail)
            if verdict != want:
                ok = False
                failures.append((slug, kind, verdict, tail))
        c, n = row.get("careful_metric"), row.get("naive_metric")
        # a careful reference that costs nothing at all is the ideal case, not a
        # missing measurement; report it as unbounded rather than as None
        if c is None or n is None:
            row["separation"] = None
        elif c == 0:
            row["separation"] = float("inf")
        else:
            row["separation"] = round(n / c, 1)
        row["ok"] = ok
        rows.append(row)
        sep = ("-" if row["separation"] is None
               else "inf" if row["separation"] == float("inf")
               else f"{row['separation']}x")
        print(f"  {'ok ' if ok else 'FAIL'} {slug:30} {spec['mechanism']:12} "
              f"careful={c} naive={n} sep={sep}")

    os.makedirs("data", exist_ok=True)
    json.dump(rows, open("data/synth_verify.json", "w"), indent=1)
    good = sum(1 for r in rows if r["ok"])
    print(f"\n  {good}/{len(rows)} tasks discriminate as intended")
    thin = [r for r in rows if r["ok"] and (r["separation"] or 0) < 5
            and r["separation"] != float("inf")]
    if thin:
        print(f"  separation below 5x: {[(r['slug'], r['separation']) for r in thin]}")
    for slug, kind, verdict, tail in failures:
        print(f"\n  === {slug} / {kind}: {verdict}")
        for line in tail.strip().splitlines()[-6:]:
            print(f"      {line}")
    return 0 if good == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
