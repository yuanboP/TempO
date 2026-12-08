"""Reading a draft back: floats, balance, and treadle wear."""

from collections import Counter

from .compiler import compile_draft


def warp_floats(draft):
    """Longest run of consecutive picks each warp end stays on the face."""
    program = compile_draft(draft)
    picks = program.picks()
    longest = []
    for end in range(program.ends()):
        best = 0
        run = 0
        for pick in range(picks * 2):
            if program.face(pick)[end]:
                run += 1
                best = max(best, run)
            else:
                run = 0
        longest.append(min(best, picks))
    return longest


def weft_floats(draft):
    """Longest run of consecutive ends each pick stays on the face."""
    program = compile_draft(draft)
    longest = []
    for pick in range(program.picks()):
        face = program.face(pick)
        best = 0
        run = 0
        for cell in face:
            if cell:
                run = 0
            else:
                run += 1
                best = max(best, run)
        longest.append(best)
    return longest


def treadle_wear(draft):
    """How often each treadle is pressed in one treadling repeat."""
    program = compile_draft(draft)
    counts = Counter()
    for pick in range(program.picks()):
        counts[program.treadle(pick)] += 1
    return dict(counts)


def is_balanced(draft, tolerance=0.05):
    """True when warp and weft share the face within ``tolerance``."""
    program = compile_draft(draft)
    up = 0
    total = 0
    for pick in range(program.picks()):
        face = program.face(pick)
        up += sum(1 for cell in face if cell)
        total += len(face)
    return abs(up / total - 0.5) <= tolerance
