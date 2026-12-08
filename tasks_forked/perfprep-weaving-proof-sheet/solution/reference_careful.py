"""Reference implementation (careful). Run with python3 from the repo root."""

import io
import os

TARGET = os.path.join("loomworks", "proofing.py")

IMPORT_OLD = "from .fabric import pick_face, pick_shed\n"
IMPORT_NEW = (
    "from .compiler import compile_draft\n"
    "from .fabric import pick_face, pick_shed\n"
)

ADDITION = '''

def proof_sheet(draft, repeats=1):
    """The whole drawdown as numbered point-paper lines."""
    program = compile_draft(draft)
    per_repeat = program.picks()
    lines = []
    for row in range(repeats * per_repeat):
        pick = row % per_repeat
        cells = "".join(
            WARP_MARK if up else WEFT_MARK for up in program.face(pick)
        )
        letter = treadle_letter(program.treadle(pick))
        lines.append("%4d|%s|%s" % (row + 1, cells, letter))
    return lines
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        source = handle.read()
    if IMPORT_OLD not in source:
        raise SystemExit("unexpected imports in %s" % TARGET)
    source = source.replace(IMPORT_OLD, IMPORT_NEW, 1)
    if not source.endswith("\n"):
        source += "\n"
    source += ADDITION
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(source)


if __name__ == "__main__":
    main()
