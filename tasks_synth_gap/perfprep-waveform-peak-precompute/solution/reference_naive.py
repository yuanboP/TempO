SNIPPET = """

def find_silence(clip, threshold):
    if threshold <= 0:
        raise ValueError("threshold must be positive")
    ranges = []
    run_start = None
    total = len(clip)
    for start in range(0, total, 512):
        stop = min(start + 512, total)
        if peak_between(clip, start, stop) < threshold:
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
