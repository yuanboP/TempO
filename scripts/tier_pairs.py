"""Compare two effort tiers of one model on the tasks both of them graded.

Pooled rates are the wrong instrument here. The two tiers do not always finish
the same tasks -- a build times out under one run and not the other -- so a
pooled rot rate compares two different task sets and some of the gap is just
which tasks happened to be measured. Only tasks graded by both tiers carry
information about the tier.

The sign test is over tasks where the two tiers disagree, with ties kept in the
denominator, matching how the paper's effort analysis is reported.

    python3 scripts/tier_pairs.py "M78 high=jobs/mm78,jobs/mm78-fix" \\
                                  "M78 low=jobs/mm78-low"
"""
import glob, json, math, os, sys

VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")
EMPTY_BYTES = 2000
RANK = {"PASS(efficient)": 0, "FAIL(regressed)": 1, "FAIL(correctness)": 2}


def trajectory_bytes(d):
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


def sample(dirs):
    out = {}
    for j in dirs:
        for d in sorted(glob.glob(j.rstrip("/") + "/perfprep-*/")):
            if not os.path.exists(d + "config.json"):
                continue
            task = os.path.basename(json.load(open(d + "config.json"))["task"]["path"])
            v = verdict_of(d)
            if v and trajectory_bytes(d) >= EMPTY_BYTES and task not in out:
                out[task] = v
    return out


def sign_test_p(wins, losses):
    """Two-sided exact binomial on the discordant pairs."""
    n = wins + losses
    if not n:
        return 1.0
    k = min(wins, losses)
    tail = sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def main():
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    specs = []
    for arg in sys.argv[1:3]:
        label, dirs = arg.split("=", 1)
        specs.append((label, [d for d in dirs.split(",") if d]))
    (la, da), (lb, db) = specs
    a, b = sample(da), sample(db)
    both = sorted(set(a) & set(b))
    print(f"{la}: {len(a)} graded | {lb}: {len(b)} graded | both: {len(both)}")
    if not both:
        return

    rot_a = rot_b = corr = 0
    better_a = better_b = tie = 0
    for t in both:
        va, vb = a[t], b[t]
        if va != vb:
            print(f"  {t[:44]:<44} {va:<17} {vb}")
        if RANK[va] < RANK[vb]:
            better_a += 1
        elif RANK[vb] < RANK[va]:
            better_b += 1
        else:
            tie += 1
        # rot has the correct solutions as its denominator, so a task only
        # counts when both tiers produced a working patch
        if "FAIL(correctness)" not in (va, vb):
            corr += 1
            rot_a += va == "FAIL(regressed)"
            rot_b += vb == "FAIL(regressed)"

    p = sign_test_p(better_a, better_b)
    print(f"\npaired on {len(both)} tasks")
    print(f"  {la} better on {better_a}, {lb} better on {better_b}, tie on {tie}")
    print(f"  two-sided sign test over the {better_a + better_b} discordant "
          f"pairs: p={p:.4f}")
    if corr:
        print(f"  rot among the {corr} tasks both solved: "
              f"{la} {rot_a}/{corr} ({100*rot_a/corr:.0f}%), "
              f"{lb} {rot_b}/{corr} ({100*rot_b/corr:.0f}%)")
    else:
        print("  no task was solved correctly by both tiers, so rot is undefined here")


if __name__ == "__main__":
    main()
