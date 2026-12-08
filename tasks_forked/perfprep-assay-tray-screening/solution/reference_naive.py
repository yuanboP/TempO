import io
import os

PATH = os.path.join("assaylab", "screening.py")

ADDITION = '''

def screen_batch(samples, threshold=DEFAULT_THRESHOLD):
    "Screen a whole tray and return one report."
    results = []
    for sample in samples:
        results.append(screen_one(sample, threshold))
    return ScreenReport(tuple(results))
'''

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source + ADDITION)

print("applied naive reference to " + PATH)
