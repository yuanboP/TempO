SNIPPET = """

def find_silence(clip, threshold):
    if threshold <= 0:
        raise ValueError("threshold must be positive")
    from tapedeck.clip import WINDOW
    ranges = []
    run_start = None
    total = len(clip)
    for index, bar in enumerate(clip.bars):
        start = index * WINDOW
        if bar < threshold:
            if run_start is None:
                run_start = start
        elif run_start is not None:
            ranges.append((run_start, start))
            run_start = None
    if run_start is not None:
        ranges.append((run_start, total))
    return ranges
"""

with open("tapedeck/levels.py", "a") as out:
    out.write(SNIPPET)
