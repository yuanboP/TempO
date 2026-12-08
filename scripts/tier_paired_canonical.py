"""Redo the effort-tier question per task instead of on pooled rates.

The submitted paper compared two pooled rot rates per ladder step and sign-tested
across ladders. That is weaker than it looks even on full coverage, because rot's
denominator is the correct solutions and the two tiers do not get the same tasks
correct: a tier can "lower rot" by failing the feature on a task it previously
only over-spent on, which removes that task from the denominator rather than
fixing anything.

This compares the same cells task by task. For one ladder step, each task falls
into one of three buckets:

  higher tier better   the verdict improves (gap -> efficient, or incorrect -> gap)
  lower tier better    it degrades
  tie                  identical verdict

and the sign test runs over the discordant tasks. Rot is also recomputed on the
tasks both tiers solved correctly, which is the only subset where a rot
comparison is about cost rather than about coverage.

    python3 scripts/tier_paired_canonical.py
    python3 scripts/tier_paired_canonical.py --verbose
"""
import collections, json, math, sys

ORDER = ["low", "medium", "high", "xhigh", "ultra", "max"]
RANK = {"PASS(efficient)": 0, "FAIL(regressed)": 1, "FAIL(correctness)": 2}
VERBOSE = "--verbose" in sys.argv


def sign_test_p(wins, losses):
    n = wins + losses
    if not n:
        return 1.0
    k = min(wins, losses)
    return min(1.0, 2 * sum(math.comb(n, i) for i in range(k + 1)) / 2 ** n)


def main():
    grid = collections.defaultdict(dict)       # (model, tier) -> task -> verdict
    for r in json.load(open("data/canonical_cell_index.json")):
        grid[(r["model"], r["tier"])][r["task"]] = r["verdict"]

    by_model = collections.defaultdict(dict)
    for (model, tier), cells in grid.items():
        by_model[model][tier] = cells

    steps = []
    for model in sorted(by_model):
        tiers = [t for t in ORDER if t in by_model[model]]
        if len(tiers) < 2:
            continue
        base = tiers[0]
        for higher in tiers[1:]:
            a, b = by_model[model][base], by_model[model][higher]
            tasks = sorted(set(a) & set(b))
            up = sum(RANK[b[t]] < RANK[a[t]] for t in tasks)
            down = sum(RANK[b[t]] > RANK[a[t]] for t in tasks)
            # rot only over tasks both tiers got functionally right
            both = [t for t in tasks
                    if "FAIL(correctness)" not in (a[t], b[t])]
            rot_a = sum(a[t] == "FAIL(regressed)" for t in both)
            rot_b = sum(b[t] == "FAIL(regressed)" for t in both)
            steps.append({
                "model": model, "base": base, "higher": higher,
                "n_tasks": len(tasks), "higher_better": up, "lower_better": down,
                "tie": len(tasks) - up - down,
                "n_both_correct": len(both), "rot_base": rot_a, "rot_higher": rot_b,
                "p_within_step": round(sign_test_p(up, down), 4),
            })
            if VERBOSE:
                print(f"\n{model} {base} -> {higher}")
                for t in tasks:
                    if a[t] != b[t]:
                        print(f"    {t[:40]:<40} {a[t]:<17} {b[t]}")

    print(f"{'model':<22}{'step':<16}{'better':>7}{'worse':>6}{'tie':>5}"
          f"   {'rot on shared correct':<24}")
    for s in steps:
        shared = (f"{s['rot_base']}/{s['n_both_correct']} -> "
                  f"{s['rot_higher']}/{s['n_both_correct']}")
        print(f"{s['model']:<22}{s['base']+'->'+s['higher']:<16}"
              f"{s['higher_better']:>7}{s['lower_better']:>6}{s['tie']:>5}   {shared:<24}")

    # One sign test over ladder steps, as the paper did, but with each step's
    # direction decided by the paired task comparison rather than two pooled rates.
    step_up = sum(s["higher_better"] > s["lower_better"] for s in steps)
    step_down = sum(s["lower_better"] > s["higher_better"] for s in steps)
    step_tie = len(steps) - step_up - step_down
    p_steps = sign_test_p(step_up, step_down)

    # And one sign test over every (ladder step, task) pair, which is the finer
    # unit and does not throw away the size of each step.
    cell_up = sum(s["higher_better"] for s in steps)
    cell_down = sum(s["lower_better"] for s in steps)
    p_cells = sign_test_p(cell_up, cell_down)

    rot_base = sum(s["rot_base"] for s in steps)
    rot_high = sum(s["rot_higher"] for s in steps)
    denom = sum(s["n_both_correct"] for s in steps)

    print(f"\n{len(steps)} ladder steps")
    print(f"  by step: higher better {step_up}, lower better {step_down}, "
          f"tie {step_tie}  -> p={p_steps:.4f}")
    print(f"  by task: higher better {cell_up}, lower better {cell_down}  "
          f"-> p={p_cells:.4f}")
    print(f"  rot over the {denom} (step, task) cells both tiers solved: "
          f"{rot_base}/{denom} = {100*rot_base/denom:.0f}% at the base tier, "
          f"{rot_high}/{denom} = {100*rot_high/denom:.0f}% at the higher tier")

    json.dump({"steps": steps,
               "by_step": {"higher_better": step_up, "lower_better": step_down,
                           "tie": step_tie, "p": round(p_steps, 4)},
               "by_task": {"higher_better": cell_up, "lower_better": cell_down,
                           "p": round(p_cells, 4)},
               "rot_on_shared_correct": {"n": denom, "base": rot_base,
                                         "higher": rot_high}},
              open("data/tier_paired_canonical.json", "w"), indent=1)


if __name__ == "__main__":
    main()
