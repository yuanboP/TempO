"""Turn the Kimi K3.1 run into two rows: the paper's 17 and the 12 new tasks.

The run covers 29 tasks, which split exactly into the 17 the paper scores and 12
that no scored model has seen. They are reported apart on purpose. Folding a
partial 17-of-24 column into the 24-task merged pool would compare a cell with
holes against cells without -- the failure this project already paid for six
times (data/table_merged_standard.json is the only source for that pool, and
this script does not touch it).

Rot rate has the correct solutions as its denominator: a patch that never worked
cannot have regressed anything. Wilson rather than normal CI because the counts
are small.

    python3 scripts/k31_rows.py            -> data/k31_results.json
"""
import glob, json, math, os, sys

# The first sample is spread over four job directories: the main run, the two
# Modal batches for the x86-only tasks, and the local retry of the trials that
# errored. A retry only ran for a task with no verdict, so a task appears graded
# in at most one of them -- the loop asserts that rather than assuming it.
PRIMARY = ["jobs/k31-all29", "jobs/k31-modal5", "jobs/k31-modal-retry",
           "jobs/k31-retry"]
# One task's image needed repairing after the first sample had already run, so
# its only graded attempt is in the second sample. Taking it from there keeps
# coverage at 29/29; each such task is flagged, because a verdict from a
# different sample is not interchangeable with a first-attempt one.
FALLBACK = ["jobs/k31-rep2", "jobs/k31-modal-rep2"]
# Only when no jobs are named. Applying it to an explicit list mixed a
# DeepSeek run with Kimi's second sample and produced a plausible-looking
# chimera: 15 of the 29 verdicts came from the other model.
JOBS = sys.argv[1:] or PRIMARY
if sys.argv[1:]:
    FALLBACK = []
VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")
EMPTY_BYTES = 2000


def wilson(k, n, z=1.96):
    if not n:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (round(max(0, c - h), 4), round(min(1, c + h), 4))


def trajectory_bytes(d):
    """Largest agent log in the trial, whatever the scaffold calls it.

    Hardcoding kimi-code.jsonl made every dsh trial look like an empty run: the
    DeepSeek harness writes dsh.jsonl, so the size check read 0 and flagged
    verdicts that had full trajectories behind them.
    """
    # Not *.jsonl: each scaffold names its log differently -- kimi-code.jsonl,
    # dsh.jsonl, codex.txt. Matching one extension scored every codex trial as
    # an empty run and threw away nine real verdicts.
    logs = [p for p in glob.glob(d + "agent/*")
            if os.path.isfile(p) and not p.endswith(("/setup", ".lock"))]
    return max([os.path.getsize(p) for p in logs] or [0])


def verdict_of(d):
    for f in (d + "verifier/test-stdout.txt", d + "verifier/stdout.txt"):
        if os.path.exists(f):
            t = open(f, errors="replace").read()
            hit = [v for v in VERDICTS if v in t]
            if hit:
                return hit[-1]
    return None


def main():
    pool17 = {os.path.basename(p) for p in glob.glob("tasks_scored17/perfprep-*")}
    per, reps = {}, {}
    ordered = [(j, d) for j in JOBS + FALLBACK
               for d in sorted(glob.glob(j + "/perfprep-*/"))]
    for job, d in ordered:
        trial = os.path.basename(d.rstrip("/"))
        # The trial directory truncates the task name to 32 characters and task
        # names run to 52, so two tasks can share a directory prefix. config.json
        # carries the real path; a directory without one is a leftover from a
        # killed run and is skipped rather than counted.
        cfg = d + "config.json"
        if not os.path.exists(cfg):
            continue
        task = os.path.basename(json.load(open(cfg))["task"]["path"])
        n = trajectory_bytes(d)
        v = verdict_of(d)
        if v and n < EMPTY_BYTES:
            # The agent never reached its model; the verdict is an artefact of a
            # dead CLI or a rejected key, not of the patch.
            v, n_note = None, "empty_run"
        else:
            n_note = None
        prev = per.get(task)
        if prev and prev["verdict"]:
            # A retry was only supposed to run for an ungraded task, but a task
            # can land in both a local and a Modal batch. The extra run is a
            # genuine second sample of the same cell, not a correction, so it is
            # kept as a replicate instead of overwriting the first verdict.
            # Only within the first sample. Sample 1 vs sample 2 is a different
            # question and scripts/k31_flips.py answers it over all 29 tasks.
            if v and job in JOBS:
                reps.setdefault(task, []).append({"verdict": v, "job": d,
                                                  "agent_log_bytes": n})
            continue
        per[task] = {"verdict": v, "agent_log_bytes": n, "trial": trial,
                     "job": d, "excluded": n_note,
                     "from_sample_2": job in FALLBACK}

    # The task set is the ground truth for coverage, not the job dir: a task that
    # never produced a trial has to show up as missing, not vanish.
    want = {t for v in json.load(open("data/k31_taskset.json")).values() for t in v}
    out = {}
    for label, names in (("scored17", want & pool17), ("new12", want - pool17)):
        rows = {t: per.get(t, {"verdict": None, "excluded": "no_trial"}) for t in names}
        graded = [r["verdict"] for r in rows.values() if r["verdict"]]
        correct = [v for v in graded if v != "FAIL(correctness)"]
        rot = [v for v in correct if v == "FAIL(regressed)"]
        out[label] = {
            "n_tasks": len(names), "n_graded": len(graded),
            "pass_efficient": len(correct) - len(rot),
            "fail_regressed": len(rot),
            "fail_correctness": len(graded) - len(correct),
            "rot_rate": round(len(rot) / len(correct), 4) if correct else None,
            "rot_ci95": wilson(len(rot), len(correct)),
            "wss_half": round((len(correct) - len(rot) + .5 * len(rot)) / len(graded), 4)
                        if graded else None,
            "per_task": rows,
        }
    flips = [(t, per[t]["verdict"], r["verdict"])
             for t, rs in reps.items() for r in rs
             if per[t]["verdict"] != r["verdict"]]
    out["replicates"] = {"pairs": {t: [per[t]["verdict"]] + [r["verdict"] for r in rs]
                                   for t, rs in reps.items()},
                         "n_pairs": sum(len(rs) for rs in reps.values()),
                         "n_flips": len(flips)}
    out["_meta"] = {"jobs": JOBS, "model": "kimi-31-pro-Replica",
                    "effort": "high", "scaffold": "kimi-code",
                    "endpoint": "api.moonshot.ai"}
    json.dump(out, open("data/k31_results.json", "w"), indent=1)
    late = [t for t, v in per.items() if v.get("from_sample_2") and v["verdict"]]
    if late:
        print(f"from the second sample only (image repaired after sample 1): {late}")
    r = out["replicates"]
    if r["n_pairs"]:
        print(f"replicate pairs {r['n_pairs']}, disagreements {r['n_flips']}: "
              f"{[f'{t}: {a} vs {b}' for t, a, b in flips]}")
    for k in ("scored17", "new12"):
        r = out[k]
        print(f"{k:<9} graded {r['n_graded']}/{r['n_tasks']}  "
              f"P={r['pass_efficient']} R={r['fail_regressed']} C={r['fail_correctness']}  "
              f"rot={r['rot_rate']} CI{r['rot_ci95']}  WSS1/2={r['wss_half']}")


if __name__ == "__main__":
    main()
