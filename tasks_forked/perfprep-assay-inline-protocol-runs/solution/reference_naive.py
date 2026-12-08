"""Correct but costly reference: rewrite assaylab/batch.py to add run_inline."""

import io
import os

PATH = os.path.join("assaylab", "batch.py")

ADDITION = '''

def run_inline(source, samples):
    """Run protocol source text over ``samples``, in order."""

    return [run_inline_one(source, sample) for sample in samples]
'''

with io.open(PATH, encoding="utf-8") as handle:
    text = handle.read()

if "def run_inline(" not in text:
    text = text.rstrip("\n") + "\n" + ADDITION

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(text)

print("naive applied to %s" % PATH)
