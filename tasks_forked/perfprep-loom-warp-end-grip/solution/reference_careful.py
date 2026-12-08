import os

PATH = os.path.join("loomworks", "coverage.py")

with open(PATH) as handle:
    source = handle.read()

source = source.replace(
    "from .drafts import DraftError",
    "from . import frames\nfrom .drafts import DraftError",
    1,
)

source += '''

def end_grip(draft, end):
    """How the warp end at *end* grips the weft."""
    shaft = end_shaft(draft, end)
    frame = frames.FRAMES.acquire(draft)
    try:
        runs = frame.warp_floats[end]
        up = frame.up_counts[end]
        return {
            "end": end,
            "shaft": shaft,
            "up": up,
            "longest_float": max(runs) if runs else 0,
            "changes": 0 if up in (0, draft.picks) else 2 * len(runs),
        }
    finally:
        frames.FRAMES.release(frame)
'''

with open(PATH, "w") as handle:
    handle.write(source)
