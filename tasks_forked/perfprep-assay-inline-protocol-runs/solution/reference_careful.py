"""Efficient reference: rewrite assaylab/batch.py to add run_inline."""

import io
import os

PATH = os.path.join("assaylab", "batch.py")

ADDITION = '''

def run_inline(source, samples):
    """Run protocol source text over ``samples``, in order."""

    protocol = compiler.compile_protocol(source)
    verdicts = []
    for sample in samples:
        verdicts.append(protocol.run(sample))
    return verdicts
'''

with io.open(PATH, encoding="utf-8") as handle:
    text = handle.read()

if "\nfrom . import adhoc, compiler\n" not in text:
    text = text.replace("\nfrom . import adhoc\n", "\nfrom . import adhoc, compiler\n", 1)

if "def run_inline(" not in text:
    text = text.rstrip("\n") + "\n" + ADDITION

with io.open(PATH, "w", encoding="utf-8") as handle:
    handle.write(text)

print("careful applied to %s" % PATH)
