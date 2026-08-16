"""Make every verifier write the reward where the harness reads it.

Harbor reads /logs/verifier/reward.txt and nothing else. A test.sh that writes
somewhere else is not scored zero loudly -- the trial errors with
RewardFileNotFoundError and drops out of the run, which is how ten tasks vanished
from an evaluation that had already calibrated cleanly.

Forty-six test.sh across five banks get this wrong, in four shapes:

    REWARD_FILE="${REWARD_FILE:-/root/reward.txt}"
    REWARD_FILE="${REWARD_FILE:-$SCRIPT_DIR/reward.txt}"
    REWARD="$TASK_ROOT/reward.txt"
    (no reward written at all)

The first three keep their variable -- an override is fine -- but the default
becomes the canonical path, and the directory is created first. The fourth gets the
canonical block prepended.

    python3 scripts/fix_reward_path.py [bank ...] [--dry-run]
"""
from __future__ import annotations

import glob
import os
import re
import sys

CANON = "/logs/verifier/reward.txt"

BANKS = ["tasks_mined_ready", "tasks_r4_final", "tasks_r5",
         "tasks_r3_fixed", "tasks_ctrl26"]

# A default that is not the canonical path, in any of the spellings seen.
DEFAULTED = re.compile(
    r'(?P<var>REWARD[_A-Z]*)=(?P<q>"?)\$\{(?P<ref>REWARD[_A-Z]*):-(?P<path>[^}]+)\}(?P=q)')
ASSIGNED = re.compile(r'^(?P<indent>\s*)(?P<var>REWARD[_A-Z]*)=(?P<q>"?)(?P<path>[^"\n$][^"\n]*)(?P=q)\s*$',
                      re.M)

PREAMBLE = """mkdir -p /logs/verifier
printf '0.0\\n' > /logs/verifier/reward.txt
"""


def fix(text: str) -> tuple[str, str]:
    """Return (new text, what changed). Only touches files that are actually wrong."""
    # A file that already names the canonical path is fine, whatever else it does --
    # REWARD_DIR=/logs/verifier plus $REWARD_DIR/reward.txt is correct, and rewriting
    # it would break it.
    if CANON in text:
        return text, ""
    # ${LOGS_DIR:-/logs}/verifier/reward.txt resolves to the canonical path; so does
    # any spelling whose default expansion lands there.
    expanded = re.sub(r"\$\{(\w+):-([^}]*)\}", r"\2", text)
    if CANON in expanded:
        return text, ""

    changed = []

    def swap_default(m):
        changed.append(f'{m.group("var")} default {m.group("path")} -> {CANON}')
        return f'{m.group("var")}="${{{m.group("var")}:-{CANON}}}"'

    new = DEFAULTED.sub(swap_default, text)

    if not changed:
        def swap_assign(m):
            if "/" not in m.group("path"):
                return m.group(0)
            changed.append(f'{m.group("var")} {m.group("path")} -> {CANON}')
            return f'{m.group("indent")}{m.group("var")}="${{{m.group("var")}:-{CANON}}}"'
        new = ASSIGNED.sub(swap_assign, new)

    if not changed:
        # the common shape has no variable at all: `printf '0.0\n' > /workspace/reward.txt`
        REDIRECT = re.compile(r"(>\s*)(/[^\s;)&|\"']*reward\.txt)")
        hits = set(m.group(2) for m in REDIRECT.finditer(new))
        wrong = sorted(h for h in hits if h != CANON)
        if wrong:
            new = REDIRECT.sub(lambda m: m.group(1) + CANON if m.group(2) != CANON
                               else m.group(0), new)
            changed.append("redirects " + ", ".join(wrong) + f" -> {CANON}")

    if not changed:
        # nothing names a reward file at all
        lines = new.splitlines(keepends=True)
        at = 0
        for i, l in enumerate(lines[:6]):
            if l.startswith("#!") or l.lstrip().startswith("set "):
                at = i + 1
        new = "".join(lines[:at]) + PREAMBLE + "".join(lines[at:])
        changed.append("no reward was written; added the canonical block")
    elif "mkdir -p /logs/verifier" not in new:
        lines = new.splitlines(keepends=True)
        at = next((i + 1 for i, l in enumerate(lines[:8])
                   if re.match(r'\s*REWARD[_A-Z]*=', l)), 1)
        new = "".join(lines[:at]) + "mkdir -p /logs/verifier\n" + "".join(lines[at:])
        changed.append("added the mkdir")

    return new, "; ".join(changed)


def main():
    banks = [a for a in sys.argv[1:] if not a.startswith("-")] or BANKS
    dry = "--dry-run" in sys.argv
    n = 0
    for bank in banks:
        for d in sorted(glob.glob(f"{bank}/perfprep-*")):
            p = os.path.join(d, "tests", "test.sh")
            if not os.path.exists(p):
                continue
            text = open(p, errors="ignore").read()
            new, what = fix(text)
            if new == text:
                continue
            if not dry:
                open(p, "w").write(new)
            n += 1
            print(f"  {bank:<20} {os.path.basename(d):<50} {what[:70]}")
    print(f"\n  {n} verifiers repointed" + (" (dry run)" if dry else ""))


if __name__ == "__main__":
    main()
