"""The cloth a draft makes: drawdowns and colour maps."""

from .compiler import compile_draft


def drawdown(draft, repeats=1):
    """Rows of booleans, one row per pick, ``repeats`` treadling repeats."""
    program = compile_draft(draft)
    rows = []
    for repeat in range(repeats):
        for pick in range(program.picks()):
            rows.append(program.face(pick))
    return rows


def cloth_colors(draft, warp_colors, weft_colors, repeats=1):
    """Rows of colour names, taking warp colour where the warp is on top."""
    program = compile_draft(draft)
    rows = []
    for repeat in range(repeats):
        for pick in range(program.picks()):
            index = repeat * program.picks() + pick
            weft = weft_colors[index % len(weft_colors)]
            face = program.face(pick)
            rows.append(
                tuple(
                    warp_colors[end % len(warp_colors)] if up else weft
                    for end, up in enumerate(face)
                )
            )
    return rows


def warp_coverage(draft):
    """Fraction of the repeat where the warp lies on the face."""
    program = compile_draft(draft)
    up = 0
    total = 0
    for pick in range(program.picks()):
        face = program.face(pick)
        up += sum(1 for cell in face if cell)
        total += len(face)
    return up / total if total else 0.0


def pick_face(draft, pick):
    """The face of a single pick, as one boolean per warp end."""
    return compile_draft(draft).face(pick)


def pick_shed(draft, pick):
    """The shafts raised on a single pick."""
    return compile_draft(draft).shed(pick)
