"""Recompute leaderboard rows for named (model, tier, job) cells straight from the
job dirs and merge them into data/table_merged_standard.json (the 24-task pool
that backs paper/table1.tex). Rows are keyed by (model, tier): a recomputed cell
replaces the stale one, new cells are appended.

Usage: python3 scripts/update_merged_rows.py            # apply the CELLS below
       python3 scripts/update_merged_rows.py --dry-run  # print, don't write
"""
import glob, json, os, re, sys

CANON = "data/table_merged_standard.json"
POOL = "tasks_kimi24"          # the 24-task pool these jobs ran on
VERD = re.compile(r"PASS\(efficient\)|FAIL\(regressed\)|FAIL\(correctness\)")

# (model, tier) -> job dir under jobs/
CELLS = {
    # Kimi rows are NOT recomputed here. The kimi-cp-24* runs used a CLI whose
    # config schema has no effort field, so their three "tiers" were one setting;
    # they are superseded by jobs/kc24-* and now live under jobs_backup/. Kimi is
    # scored through scripts/pool24_map.py like every other model. Re-adding a
    # kimi-cp-24* entry here would silently reinstate the retired rows.
    # grok reruns: post-audit, full 24-task pool, allowlist fixed (crash-free).
    # These supersede the first-wave n=13 rows that predate the oracle audit.
    ("Grok-4.5", "low"): "grok-low-24b",
    ("Grok-4.5", "medium"): "grok-medium-24b",
    ("Grok-4.5", "high"): "grok-high-24b",
}


def score(job):
    """P/R/C over the pool, one verdict per task (latest trial wins)."""
    tasks = sorted(os.path.basename(d).replace("perfprep-", "")
                   for d in glob.glob(f"{POOL}/perfprep-*"))
    per = {}
    for td in glob.glob(f"jobs/{job}/perfprep-*__*"):
        name = os.path.basename(td).split("__")[0].replace("perfprep-", "")
        try:
            s = open(f"{td}/verifier/test-stdout.txt", errors="replace").read()
        except OSError:
            continue
        m = VERD.search(s)
        if m:
            per[name] = m.group(0)
    P = R = C = 0
    for t in tasks:
        # job dirs truncate long task names, so match by prefix
        v = per.get(t) or next((v for k, v in per.items() if t.startswith(k)), None)
        if v == "PASS(efficient)":
            P += 1
        elif v == "FAIL(regressed)":
            R += 1
        elif v == "FAIL(correctness)":
            C += 1
    return P, R, C


def main():
    dry = "--dry-run" in sys.argv
    rows = json.load(open(CANON))
    by_key = {(r["model"], r.get("tier")): r for r in rows}
    for (model, tier), job in CELLS.items():
        if not os.path.isdir(f"jobs/{job}"):
            print(f"  SKIP {model} {tier}: jobs/{job} missing")
            continue
        P, R, C = score(job)
        n = P + R + C
        if n == 0:
            print(f"  SKIP {model} {tier}: no verdicts in {job}")
            continue
        wss = (P + 0.5 * R) / n
        row = {"model": model, "tier": tier, "n": n, "P": P, "R": R, "C": C, "wss": wss}
        old = by_key.get((model, tier))
        tag = "update" if old else "new"
        if old:
            rows[rows.index(old)] = row
        else:
            rows.append(row)
        by_key[(model, tier)] = row
        pas = (P + R) / n
        rot = R / (P + R) if P + R else 0
        print(f"  {tag:6} {model} {tier}: n={n} P={P} R={R} C={C} "
              f"Pass={pas:.2f} Rot={rot:.0%} WSS={wss:.2f}  <- {job}")
    # for any model we just recomputed, keep ONLY the tiers computed here, so
    # stale cells from an earlier pool (e.g. Kimi-K3 'default' on 11 tasks) go
    fresh = set(CELLS)
    live = {m for m, _ in CELLS}
    rows = [r for r in rows
            if r["model"] not in live or (r["model"], r.get("tier")) in fresh]
    rows.sort(key=lambda r: -r["wss"])
    if dry:
        print("\n(dry run, not written)")
        return
    json.dump(rows, open(CANON, "w"), indent=1)
    print(f"\nwrote {len(rows)} rows -> {CANON}")


if __name__ == "__main__":
    main()
