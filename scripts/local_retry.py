"""Build a local retry config: ungraded trials, plus the ones that never ran.

Two different failures both need rerunning and only one of them is obvious.

  no verdict      the build or the agent setup died; harbor wrote an exception
  empty run       a verdict exists, but the agent never really ran: either the
                  log holds no trajectory, or the last event says the connection
                  to the endpoint dropped

The second is the dangerous one. A dropped connection to the model endpoint ends
the turn with `code: TRANSPORT`, the workspace is left untouched, and the oracle
grades that as FAIL(correctness) -- indistinguishable from a wrong patch unless
the trajectory size is checked. Leaving it in would score the model for a run it
never got to make.

Tasks whose images only build on x86 are excluded: on an arm64 host they fail
identically every time, so retrying them only costs wall-clock.

    python3 scripts/local_retry.py jobs/ds_high29.json jobs/ds-high ds-high-r2
"""
import glob, json, os, sys

VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")
EMPTY_BYTES = 2000
X86 = {
    "perfprep-cli-project-item-field-columns",
    "perfprep-elysia-nested-multipart",
    "perfprep-fiber-binding-source-order",
    "perfprep-gdu-show-symlink-target",
    "perfprep-jled-blink-n",
    "perfprep-kelivo-openrouter-server-tools",
    "perfprep-phel-lang-warn-deprecations-repeat",
    "perfprep-phoenix-test-checked-option",
}


def verdict_of(d):
    for f in (d + "verifier/test-stdout.txt", d + "verifier/stdout.txt"):
        if os.path.exists(f):
            t = open(f, errors="replace").read()
            hit = [v for v in VERDICTS if v in t]
            if hit:
                return hit[-1]
    return None


def trajectory_bytes(d):
    # Not *.jsonl: each scaffold names its log differently -- kimi-code.jsonl,
    # dsh.jsonl, codex.txt. Matching one extension scored every codex trial as
    # an empty run and threw away nine real verdicts.
    logs = [p for p in glob.glob(d + "agent/*")
            if os.path.isfile(p) and not p.endswith(("/setup", ".lock"))]
    return max([os.path.getsize(p) for p in logs] or [0])


def transport_cut(d):
    """Did the run end because the connection to the endpoint dropped?

    The size check alone is not enough. One trial worked for 274 KB of
    trajectory and then ended with `code: TRANSPORT`; the oracle graded the
    half-finished patch as FAIL(correctness), which reads as the model getting it
    wrong. The last `final` event says what actually happened.
    """
    for f in glob.glob(d + "agent/*.jsonl"):
        last = None
        for line in open(f, errors="replace"):
            if '"type":"final"' in line.replace(" ", "") or '"type": "final"' in line:
                last = line
        if not last:
            continue
        try:
            reason = (json.loads(last).get("reason") or {})
        except json.JSONDecodeError:
            continue
        err = reason.get("error") or {}
        if reason.get("kind") == "error" and err.get("code") in ("TRANSPORT", "PI_AI_ERROR"):
            return True
    return False


def main():
    base_cfg = sys.argv[1]
    jobdirs = sys.argv[2:-1] or [sys.argv[2]]
    name = sys.argv[-1]
    done, empty = set(), set()
    for j in jobdirs:
        for d in sorted(glob.glob(j + "/perfprep-*/")):
            if not os.path.exists(d + "config.json"):
                continue
            task = os.path.basename(json.load(open(d + "config.json"))["task"]["path"])
            v = verdict_of(d)
            if not v:
                continue
            if trajectory_bytes(d) < EMPTY_BYTES or transport_cut(d):
                empty.add(task)
            else:
                done.add(task)
    done -= empty

    roots = json.load(open("data/k31_taskset.json"))
    want = {t for v in roots.values() for t in v}
    todo = want - done - X86
    ds = [{"path": r, "task_names": sorted(set(n) & todo)}
          for r, n in roots.items() if set(n) & todo]
    out = f"jobs/{name.replace('-', '_')}.json"
    json.dump(dict(json.load(open(base_cfg)), job_name=name, datasets=ds),
              open(out, "w"), indent=1)
    print(f"{len(done)} graded, {len(empty)} empty runs, "
          f"{len(X86 & want)} x86-only skipped, {len(todo)} to rerun -> {out}")
    if empty:
        print("  empty runs (agent never reached its model):", sorted(empty))


if __name__ == "__main__":
    main()
