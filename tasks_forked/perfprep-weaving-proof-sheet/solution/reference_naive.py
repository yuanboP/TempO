"""Reference implementation (naive but correct). Run with python3 from the repo root."""

import io
import os

TARGET = os.path.join("loomworks", "proofing.py")

ADDITION = '''

def proof_sheet(draft, repeats=1):
    """The whole drawdown as numbered point-paper lines."""
    per_repeat = draft.picks()
    lines = []
    for row in range(repeats * per_repeat):
        pick = row % per_repeat
        letter = treadle_letter(draft.treadling[pick])
        lines.append("%4d|%s|%s" % (row + 1, pick_line(draft, pick), letter))
    return lines
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        source = handle.read()
    if not source.endswith("\n"):
        source += "\n"
    source += ADDITION
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)


if __name__ == "__main__":
    main()
