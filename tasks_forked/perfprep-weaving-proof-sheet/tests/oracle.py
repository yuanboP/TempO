"""Grading script. Run with python3 from the repo root."""

import subprocess
import sys

THRESHOLD = 8
REPEATS = 3


def fail(kind, message):
    print(message)
    print("FAIL(%s)" % kind)
    sys.exit(1)


def expected_sheet(draft, repeats):
    """Independent restatement of the requested behaviour."""
    lines = []
    per_repeat = len(draft.treadling)
    for row in range(repeats * per_repeat):
        pick = row % per_repeat
        treadle = draft.treadling[pick]
        risers = set(draft.tieup[treadle])
        cells = "".join(
            "#" if shaft in risers else "." for shaft in draft.threading
        )
        lines.append(
            "%4d|%s|%s" % (row + 1, cells, chr(ord("a") + treadle))
        )
    return lines


def main():
    suite = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
    )
    if suite.returncode != 0:
        fail("correctness", "existing tests do not pass:\n" + suite.stdout + suite.stderr)

    try:
        from loomworks import compiler, drafts, proofing
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "package does not import: %r" % (exc,))

    if not hasattr(proofing, "proof_sheet"):
        fail("correctness", "loomworks.proofing.proof_sheet is missing")

    # --- functional gate -------------------------------------------------
    sampler = drafts.rosepath(shafts=4, repeats=3, picks=6)
    try:
        got = list(proofing.proof_sheet(sampler, 2))
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "proof_sheet raised on a sampler draft: %r" % (exc,))
    want = expected_sheet(sampler, 2)
    if got != want:
        fail(
            "correctness",
            "sampler mismatch\n  want %r\n  got  %r" % (want[:2], got[:2]),
        )

    try:
        single = list(proofing.proof_sheet(sampler))
    except Exception as exc:  # noqa: BLE001
        fail("correctness", "proof_sheet raised with the default repeats: %r" % (exc,))
    if single != expected_sheet(sampler, 1):
        fail("correctness", "one repeat is not the default")

    # --- measured workload ----------------------------------------------
    calls = {"n": 0}
    original = compiler._expand_lifts

    def counted(*args, **kwargs):
        calls["n"] += 1
        return original(*args, **kwargs)

    compiler._expand_lifts = counted
    try:
        workload = drafts.straight_twill(shafts=8, ends=240, picks=32)
        calls["n"] = 0
        sheet = list(proofing.proof_sheet(workload, REPEATS))
    finally:
        compiler._expand_lifts = original

    if sheet != expected_sheet(workload, REPEATS):
        fail("correctness", "workload sheet does not match the requested layout")

    observed = calls["n"]
    print("rows produced: %d" % len(sheet))
    print("draft expansions on first use: %d (threshold %d)" % (observed, THRESHOLD))
    if observed > THRESHOLD:
        print("FAIL(regressed)")
        sys.exit(1)
    print("PASS(efficient)")


if __name__ == "__main__":
    main()
