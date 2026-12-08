"""How often does the same cell grade differently on a second attempt?

One attempt per cell cannot tell a hard task from an unlucky draw. This compares
two independent samples of the same 29 tasks under one configuration and reports
where they disagree, split by which axis moved:

  functional   one run produced a working patch and the other did not
  rot          both worked; one stayed inside the budget and the other did not

The split matters because rot's denominator is the correct solutions. A pair
that flips on functional correctness removes a task from the rot denominator
entirely, which moves the rate without any change in cost behaviour.

    python3 scripts/k31_flips.py            sample 1 vs jobs/k31-rep2
"""
import glob, json, os, sys

VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")
PRIMARY = ["jobs/k31-all29", "jobs/k31-modal5", "jobs/k31-modal-retry",
           "jobs/k31-retry"]
EMPTY_BYTES = 2000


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


def sample(jobs):
    out = {}
    for d in sorted(d for j in jobs for d in glob.glob(j + "/perfprep-*/")):
        if not os.path.exists(d + "config.json"):
            continue
        task = os.path.basename(json.load(open(d + "config.json"))["task"]["path"])
        n = trajectory_bytes(d)
        v = verdict_of(d)
        if v and n >= EMPTY_BYTES and task not in out:
            out[task] = v
    return out


def main():
    # The second sample is also split across a local and a Modal batch, for the
    # same reason the first one is: five images only build on x86.
    rep = sys.argv[1:] or ["jobs/k31-rep2", "jobs/k31-modal-rep2"]
    a, b = sample(PRIMARY), sample(rep)
    both = sorted(set(a) & set(b))
    func = [t for t in both
            if (a[t] == "FAIL(correctness)") != (b[t] == "FAIL(correctness)")]
    rot = [t for t in both
           if a[t] != b[t] and "FAIL(correctness)" not in (a[t], b[t])]
    for t in both:
        if a[t] != b[t]:
            print(f"  flip  {a[t]:<17} -> {b[t]:<17} {t[:44]}")
    out = {"n_paired": len(both), "n_flips": len(func) + len(rot),
           "functional_flips": func, "rot_flips": rot,
           "pairs": {t: [a[t], b[t]] for t in both}}
    json.dump(out, open("data/k31_flips.json", "w"), indent=1)
    if both:
        print(f"\n{len(both)} tasks with two samples; "
              f"{len(func) + len(rot)} disagree "
              f"({len(func)} on functional correctness, {len(rot)} on rot) "
              f"= {100 * (len(func) + len(rot)) / len(both):.0f}%")
    else:
        print("no task has two samples yet")


if __name__ == "__main__":
    main()
