import io, sys

PATH = "warproom/reports.py"

BLOCK = """

from .planning import plan_piece


def shed_report(pieces):
    # One row per piece, in the order given.
    rows = []
    for piece in pieces:
        plan = plan_piece(piece)
        rows.append(
            {
                "piece": plan.piece_id,
                "model": plan.model,
                "shafts": list(plan.shafts),
                "lift_groups": list(plan.lift_groups),
                "warp_ends": plan.warp_ends,
                "reed_dents": plan.reed_dents,
                "sheds": plan.sheds,
                "picks": plan.picks,
            }
        )
    return rows
"""

with io.open(PATH, "r", encoding="utf-8") as fh:
    text = fh.read()

marker = "\ndef shed_report("
if marker in text:
    text = text[: text.index(marker)]
text = text.rstrip() + "\n" + BLOCK

with io.open(PATH, "w", encoding="utf-8") as fh:
    fh.write(text)

sys.stdout.write("patched %s\n" % PATH)
