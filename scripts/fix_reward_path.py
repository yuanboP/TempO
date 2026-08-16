"""Repoint a verifier's reward file, and refuse to write anything that does not parse.

Harbor reads /logs/verifier/reward.txt and nothing else. A test.sh that writes
elsewhere does not score zero -- the trial errors with RewardFileNotFoundError and
drops out of the run, so a task that calibrates cleanly disappears without a verdict.

The first attempt at this fix rewrote every occurrence of something ending in
reward.txt and broke three verifiers: it replaced the literal inside
`verdict="FAIL(correctness)"` and inside a line of Java embedded in a heredoc,
turning valid scripts into syntax errors. The trials then failed for a new reason
that looked exactly like the old one.

So this does two things differently. It only touches an assignment whose right-hand
side is a path ending in reward.txt, or a redirect target -- never a bare occurrence
in the middle of a line. And it runs `bash -n` on the result, restoring the original
if the edit did not parse.

    python3 scripts/fix_reward_path.py [bank ...] [--dry-run]
"""
from __future__ import annotations

import glob
import os
import re
import subprocess
import sys

CANON = "/logs/verifier/reward.txt"
BANKS = ["tasks_mined_ready", "tasks_r4_final", "tasks_r5",
         "tasks_r3_fixed", "tasks_ctrl26"]

# NAME="<path>reward.txt" or NAME=${NAME:-<path>reward.txt}, alone on its line
ASSIGN = re.compile(
    r'^(?P<indent>\s*)(?P<kw>(?:readonly\s+|export\s+)?)(?P<var>\w*[Rr][Ee][Ww][Aa][Rr][Dd]\w*)='
    r'(?P<rhs>"[^"\n]*reward\.txt"|\'[^\'\n]*reward\.txt\'|\$\{[^}]*reward\.txt\}|[^\s;"\'\n]*reward\.txt)\s*$',
    re.M | re.I)

# > /some/path/reward.txt, as a redirect
REDIRECT = re.compile(r'(?P<op>>>?\s*)(?P<q>"?)(?P<path>[^\s;)&|"\'\n]*reward\.txt)(?P=q)')


def resolved(text: str) -> str:
    """The script with ${VAR:-default} and simple assignments expanded once."""
    out = re.sub(r"\$\{(\w+):-([^}]*)\}", r"\2", text)
    for m in re.finditer(r'^\s*(?:readonly\s+|export\s+)?(\w+)="?([^"\n]+?)"?\s*$', out, re.M):
        name, value = m.group(1), m.group(2)
        out = out.replace("${" + name + "}", value).replace("$" + name, value)
    return out


def repoint(text):
    changed = []

    # The common shape is `reward_file="${REWARD_FILE:-$tests_dir/reward.txt}"`, a
    # deliberate override hook whose default happens to be wrong. Setting the hook
    # at the top of the script is the smallest possible change: the assignment, the
    # redirects and any later use all follow it, and nothing is rewritten.
    if re.search(r'\$\{REWARD_FILE:-', text):
        lines = text.splitlines(keepends=True)
        at = next((i + 1 for i, l in enumerate(lines[:8])
                   if l.startswith("#!") or l.lstrip().startswith("set ")), 1)
        text = ("".join(lines[:at])
                + 'REWARD_FILE="${REWARD_FILE:-' + CANON + '}"\n'
                + "mkdir -p \"$(dirname \"$REWARD_FILE\")\"\n"
                + "".join(lines[at:]))
        return text, ["REWARD_FILE default -> " + CANON]

    def fix_assign(m):
        if CANON in m.group("rhs"):
            return m.group(0)
        changed.append(m.group("var") + "=" + m.group("rhs"))
        return m.group("indent") + m.group("kw") + m.group("var") + '="' + CANON + '"'

    new = ASSIGN.sub(fix_assign, text)

    def fix_redirect(m):
        # A redirect to "$REWARD_FILE" follows an assignment this pass already
        # corrected, so leave it. A redirect to "$SCRIPT_DIR/reward.txt" is a
        # directory variable with the filename appended and has to be replaced.
        path = m.group("path")
        if path == CANON:
            return m.group(0)
        if path.startswith("$") and not re.search(r"/reward\.txt$", path):
            return m.group(0)
        changed.append("> " + m.group("path"))
        return m.group("op") + '"' + CANON + '"'

    new = REDIRECT.sub(fix_redirect, new)

    if changed and "mkdir -p /logs/verifier" not in new:
        lines = new.splitlines(keepends=True)
        at = next((i + 1 for i, l in enumerate(lines[:8])
                   if l.startswith("#!") or l.lstrip().startswith("set ")), 1)
        new = "".join(lines[:at]) + "mkdir -p /logs/verifier\n" + "".join(lines[at:])
        changed.append("+mkdir")
    return new, changed


def main():
    banks = [a for a in sys.argv[1:] if not a.startswith("-")] or BANKS
    dry = "--dry-run" in sys.argv
    fixed = skipped = broken = unknown = 0
    for bank in banks:
        for d in sorted(glob.glob(bank + "/perfprep-*")):
            p = os.path.join(d, "tests", "test.sh")
            if not os.path.exists(p):
                continue
            original = open(p, errors="ignore").read()
            if CANON in resolved(original):
                skipped += 1
                continue
            new, changed = repoint(original)
            if not changed:
                unknown += 1
                print("  ?  " + bank + "/" + os.path.basename(d) + ": no reward path I can see")
                continue
            if dry:
                fixed += 1
                print("  ok " + bank + "/" + os.path.basename(d).ljust(50) + ", ".join(changed)[:60])
                continue
            open(p, "w").write(new)
            # a repoint that does not parse is worse than the bug it fixes
            if subprocess.run(["bash", "-n", p], capture_output=True).returncode != 0:
                open(p, "w").write(original)
                broken += 1
                print("  !! " + bank + "/" + os.path.basename(d) + ": edit did not parse, reverted")
                continue
            fixed += 1
            print("  ok " + bank + "/" + os.path.basename(d).ljust(50) + ", ".join(changed)[:60])
    print("\n  %d repointed, %d already correct, %d reverted, %d unrecognised%s"
          % (fixed, skipped, broken, unknown, " (dry run)" if dry else ""))


if __name__ == "__main__":
    main()
