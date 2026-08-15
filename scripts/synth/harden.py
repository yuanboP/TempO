"""Strip the tells out of the authored repositories.

The first evaluation run scored 24/24 PASS for gpt-5.6-sol at high effort: zero
rot. The trajectories say why. The repositories explain themselves:

    "The polygon is read once, here, at construction ... so no query has to read
     vertices again."
    "That is why regions derive their geometry once, when they are built."
    def test_bounding_box_of_all_reads_no_vertices(self): ...

That is not a hidden cost, it is a labelled one. An agent that reads the module --
and at this size it reads all of it in one command -- is being told the answer.

This pass removes the labels while leaving the mechanism itself untouched, so the
careful solution stays derivable from ordinary code and the task stays dual:

  1. the counter module stops looking like a benchmark instrument and starts
     looking like ordinary process telemetry
  2. every comment and docstring sentence whose job is to explain why the cheap
     path exists is deleted
  3. in-repo tests that assert a cost property are deleted

It rewrites the generator modules in scripts/synth/, not the built tasks, so the
change survives the next build.

    python3 scripts/synth/harden.py [--dry-run]
"""
from __future__ import annotations

import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

# --------------------------------------------------------------------------
# 1. the counter module: renamed, and described the way a real service would
#    describe its own metrics
# --------------------------------------------------------------------------
RENAMES = [
    ('REPO["', None),          # marker only; the real work is the pairs below
]

MODULE_RENAMES = [
    ("stats.py", "metrics.py"),
    ("stats.mjs", "metrics.mjs"),
    ("from .stats import", "from .metrics import"),
    ('from "./stats.mjs"', 'from "./metrics.mjs"'),
    ('from "./stats.mjs";', 'from "./metrics.mjs";'),
    (".stats import counter", ".metrics import counter"),
]

PY_COUNTER_DOC = '"""Process-wide counters, exported by the service metrics endpoint."""'
JS_COUNTER_DOC = "// Process-wide counters, exported by the service metrics endpoint."

# The docstrings and comments the counter modules currently carry.
COUNTER_DOCS = [
    ('"""A counter the test suite and tooling use to observe router work."""', PY_COUNTER_DOC),
    ('"""A counter the test suite uses to observe graph work."""', PY_COUNTER_DOC),
    ('"""A counter the test suite uses to observe formatter compilation."""', PY_COUNTER_DOC),
    ('"""A counter the test suite uses to observe geometry work."""', PY_COUNTER_DOC),
]

# --------------------------------------------------------------------------
# 2. sentences whose only job is to explain the mechanism
#
# Every entry here is a phrase I wrote to make the construct legible to a human
# reviewer. To the agent under test it is the answer key.
# --------------------------------------------------------------------------
DIDACTIC = [
    r"counted",
    r"unit of cost",
    r"which is why",
    r"that is why",
    r"the whole reason",
    r"exists to avoid",
    r"expected to come through",
    r"is the expensive",
    r"expensive (?:half|thing|operation)",
    r"already demonstrates",
    r"instead of asking",
    r"instead of measuring",
    r"no query has to",
    r"does not have to",
    r"only has to",
    r"never has to",
    r"not free to read",
    r"on a real (?:atlas|graph|tree|module|service|repository)",
    r"so a second",
    r"so that the cost",
    r"paid once rather than",
    r"resolve once, apply many",
    r"one walk, every rule",
    r"measure once",
    r"derived once",
    r"once, at load",
    r"once and (?:cached|kept|stored)",
    r"many writes, one paint",
    r"one agent, many paths",
    r"many paths\.",
    r"one template, many",
    r"probed once",
    r"compiled once",
    r"read once",
    r"built at (?:registration|layout) time",
    r"at registration time",
    r"at layout time",
    r"rather than (?:a scan|one per|repeating|asking)",
    r"is a map lookup",
    r"is a lookup",
    r"cheap",
    r"repeatedly is exactly what",
    r"worth having",
    r"that is the shape",
    r"which is what makes",
    r"which makes .* cheap",
    r"the dominant cost",
    r"dominant",
    r"is what makes",
    r"why the client buffers",
    r"why callers",
    r"why regions",
    r"why the resolver",
    r"why the layout",
    r"why the index",
    r"costs the same",
    r"same request as",
    r"whatever the payload",
    r"whatever the batch size",
    r"per host rather than",
    r"once rather than",
]
DIDACTIC_RE = re.compile("|".join(DIDACTIC), re.IGNORECASE)

COMMENT_PREFIXES = ("#", "//")

# --------------------------------------------------------------------------
# 3. in-repo tests that assert a cost property
# --------------------------------------------------------------------------
COST_TEST_NAME = re.compile(
    r"def (test_\w*(?:cost|cach|index|scan|pass|reuse|precomput|load|"
    r"vertices|compil|batch|paint|probe|lookup|limit)\w*)\(", re.IGNORECASE
)
COST_ASSERT_JS = re.compile(r'^\s*assert\(\s*counter\.get\(', re.MULTILINE)
COST_ASSERT_JS_VAR = re.compile(r'^\s*(?:const|let)\s+\w+\s*=\s*counter\.get\(', re.MULTILINE)


def strip_didactic_lines(body: str) -> tuple[str, int]:
    """Drop comment lines, and docstring lines, that explain the mechanism."""
    out = []
    removed = 0
    in_doc = False
    doc_quote = None
    for line in body.split("\n"):
        stripped = line.strip()

        # track triple-quoted docstrings so a didactic sentence inside one can be
        # dropped without touching the quotes themselves
        if not in_doc:
            for quote in ('"""', "'''"):
                if stripped.startswith(quote) and not stripped.endswith(quote, 3):
                    in_doc, doc_quote = True, quote
                    break
        elif doc_quote and doc_quote in stripped:
            in_doc, doc_quote = False, None
            out.append(line)
            continue

        is_comment = stripped.startswith(COMMENT_PREFIXES)
        if (is_comment or in_doc) and DIDACTIC_RE.search(stripped):
            # never delete the line that opens or closes a docstring
            if stripped.startswith(('"""', "'''")) or stripped.endswith(('"""', "'''")):
                out.append(line)
                continue
            removed += 1
            continue
        out.append(line)

    # collapse the blank comment lines and blank docstring lines a deletion leaves
    text = "\n".join(out)
    text = re.sub(r"\n(\s*(?://|#)\s*\n){2,}", "\n", text)
    text = re.sub(r"\n{4,}", "\n\n\n", text)
    return text, removed


def strip_python_cost_tests(body: str) -> tuple[str, int]:
    """Remove whole test methods that assert a cost property."""
    lines = body.split("\n")
    out = []
    i = 0
    removed = 0
    while i < len(lines):
        match = COST_TEST_NAME.search(lines[i])
        if match:
            indent = len(lines[i]) - len(lines[i].lstrip())
            block = [lines[i]]
            j = i + 1
            while j < len(lines):
                nxt = lines[j]
                if nxt.strip() == "":
                    block.append(nxt)
                    j += 1
                    continue
                if len(nxt) - len(nxt.lstrip()) <= indent:
                    break
                block.append(nxt)
                j += 1
            # only drop it if the body actually touches the counter
            if any("counter" in b for b in block):
                removed += 1
                i = j
                continue
        out.append(lines[i])
        i += 1
    return "\n".join(out), removed


def strip_js_cost_asserts(body: str) -> tuple[str, int]:
    """Remove assertions on counter values from the JavaScript test runner."""
    lines = body.split("\n")
    out = []
    removed = 0
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("assert(") and "counter.get(" in stripped:
            removed += 1
            continue
        if stripped.startswith("counter.reset();") and "reset" in stripped:
            # a reset with nothing left to measure is noise
            removed += 1
            continue
        out.append(line)
    text = "\n".join(out)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text, removed


REPO_SPAN = re.compile(r'^REPO\["[^"]+"\] = (\'\'\'|""")\n(.*?)^\1\n', re.MULTILINE | re.DOTALL)

# The counter module was 24 near-copies of a docstring that announced what the
# benchmark measures. One canonical body, phrased the way a service describes its
# own telemetry, replaces all of them.
CANON_PY_COUNTER = '''"""Runtime counters.

Incremented in place and read by the metrics endpoint and by the test suite.
"""


class Counter:
    def __init__(self):
        self.values = {}

    def bump(self, key, n=1):
        self.values[key] = self.values.get(key, 0) + n

    def get(self, key):
        return self.values.get(key, 0)

    def reset(self):
        self.values.clear()


counter = Counter()
'''

CANON_JS_COUNTER = '''// Runtime counters.
//
// Incremented in place and read by the metrics endpoint and by the test suite.

const values = new Map();

export const counter = {
  bump(key, n = 1) {
    values.set(key, (values.get(key) || 0) + n);
  },
  get(key) {
    return values.get(key) || 0;
  },
  reset() {
    values.clear();
  },
};
'''

COUNTER_MODULE = re.compile(
    r'^(REPO\["[^"]*metrics\.(py|mjs)"\] = (?:\'\'\'|"""))\n.*?^(\'\'\'|""")$',
    re.MULTILINE | re.DOTALL,
)


def canonicalise_counter_module(source: str) -> tuple[str, int]:
    """Give every task the same neutral counter module."""
    def swap(match):
        body = CANON_PY_COUNTER if match.group(2) == "py" else CANON_JS_COUNTER
        return f"{match.group(1)}\n{body}{match.group(3)}"

    new, n = COUNTER_MODULE.subn(swap, source)
    return new, n


def harden(path: str, dry_run: bool) -> dict:
    source = open(path).read()
    original = source
    counts = {"didactic": 0, "py_tests": 0, "js_asserts": 0, "renames": 0}

    # Only the authored repository is rewritten. The generator's own docstring
    # explains the trap and the oracle's comments explain the gates -- neither is
    # visible to the agent, and both are worth keeping.
    def transform(match):
        quote, body = match.group(1), match.group(2)
        body, n1 = strip_didactic_lines(body)
        body, n2 = strip_python_cost_tests(body)
        body, n3 = strip_js_cost_asserts(body)
        counts["didactic"] += n1
        counts["py_tests"] += n2
        counts["js_asserts"] += n3
        return f"{match.group(0)[:match.group(0).index(quote) + len(quote)]}\n{body}{quote}\n"

    source = REPO_SPAN.sub(transform, source)
    source, n = canonicalise_counter_module(source)
    counts["renames"] += n

    # the counter module is renamed everywhere, including in the oracle and the
    # references, or nothing would import
    for old, new in COUNTER_DOCS:
        if old in source:
            source = source.replace(old, new)
            counts["renames"] += 1
    for old, new in MODULE_RENAMES:
        if old in source:
            counts["renames"] += source.count(old)
            source = source.replace(old, new)

    if source != original and not dry_run:
        open(path, "w").write(source)
    counts["changed"] = source != original
    return counts


def main():
    dry_run = "--dry-run" in sys.argv
    files = sorted(glob.glob(os.path.join(HERE, "t[0-9][0-9]_*.py")))
    totals = {"didactic": 0, "py_tests": 0, "js_asserts": 0, "renames": 0}
    for path in files:
        counts = harden(path, dry_run)
        if counts["changed"]:
            print(f"  {os.path.basename(path):42s} "
                  f"didactic={counts['didactic']:2d} "
                  f"py_tests={counts['py_tests']} "
                  f"js_asserts={counts['js_asserts']:2d} "
                  f"renames={counts['renames']}")
        for key in totals:
            totals[key] += counts[key]
    print(f"\n  removed {totals['didactic']} didactic lines, "
          f"{totals['py_tests']} cost tests, {totals['js_asserts']} cost assertions; "
          f"{totals['renames']} renames")
    if dry_run:
        print("  (dry run: nothing written)")


if __name__ == "__main__":
    main()
