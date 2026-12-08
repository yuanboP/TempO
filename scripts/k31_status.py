"""Where is the Kimi K3.1 run, and is any of it an empty run?

A trial whose agent log is tiny never reached its model: an auth failure, an
exhausted balance or a CLI that died at import all land as FAIL(correctness),
which is indistinguishable from a wrong patch unless the log is checked. So the
agent log size is printed next to every verdict and the summary counts the
suspicious ones separately.

    python3 scripts/k31_status.py            jobs/k31-all29
    python3 scripts/k31_status.py <job dir>
"""
import collections, glob, json, os, sys

VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")
EMPTY_BYTES = 2000          # a real trajectory is tens of kilobytes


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
    job = sys.argv[1] if len(sys.argv) > 1 else "jobs/k31-all29"
    tally, empty, rows = collections.Counter(), [], []
    for d in sorted(glob.glob(job + "/perfprep-*/")):
        n = trajectory_bytes(d)
        v = verdict_of(d)
        exc = ""
        if os.path.exists(d + "exception.txt"):
            exc = open(d + "exception.txt", errors="replace").read().strip().splitlines()[-1][:40]
        cfg = d + "config.json"
        if not os.path.exists(cfg):
            continue        # leftover directory from a killed run
        name = os.path.basename(json.load(open(cfg))["task"]["path"])
        rows.append((n, v, exc, name))
        if v:
            tally[v] += 1
            if n < EMPTY_BYTES:
                empty.append(name)
        elif exc:
            tally["ERROR"] += 1
        else:
            tally["running"] += 1
    for n, v, exc, name in rows:
        print(f"{n:>9} {str(v):<17} {exc:<42} {name[:46]}")
    total = len(json.load(open("data/k31_taskset.json")).items()) and sum(
        len(v) for v in json.load(open("data/k31_taskset.json")).values())
    print(f"\n{len(rows)}/{total} started  " +
          "  ".join(f"{k}={v}" for k, v in sorted(tally.items())))
    if empty:
        print(f"EMPTY RUN (verdict but no trajectory): {len(empty)} -> {empty[:4]}")


if __name__ == "__main__":
    main()
