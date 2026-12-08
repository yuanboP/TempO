import io
import os

PATH = os.path.join("assaylab", "screening.py")

ADDITION = '''

def screen_batch(samples, threshold=DEFAULT_THRESHOLD):
    "Screen a whole tray and return one report."
    bench = Bench()
    try:
        results = []
        for sample in samples:
            results.append(_verdict(bench.measure(sample), threshold))
    finally:
        bench.release()
    return ScreenReport(tuple(results))
'''

with io.open(PATH, encoding="utf-8") as handle:
    source = handle.read()

if "from .bench import Bench" not in source:
    source = source.replace(
        "from .api import measure_one",
        "from .api import measure_one\nfrom .bench import Bench",
        1,
    )

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(source + ADDITION)

print("applied careful reference to " + PATH)
