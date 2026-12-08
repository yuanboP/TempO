import os
import subprocess
import sys

THRESHOLD = 8

GATE = '''
import sys

from stencilworks.catalog import block_letters, house_panel
from stencilworks.geometry import Glyph, Panel
from stencilworks import proofs

WORDS = ["OPEN", "SALE", "CLOSED", "PARK HERE", "NO EXIT", "STAFF"]
SIZES = ["yard", "window", "door"]


def workload(count=42):
    panels = []
    for i in range(count):
        word = WORDS[i % len(WORDS)]
        panel = house_panel("panel-%02d" % i, SIZES[i % len(SIZES)], block_letters(word))
        panel.add(Glyph("|", i % 9, 9 + (i % 5), 3, 4))
        panels.append(panel)
    return panels


def expected_row(panel):
    hit = set()
    for glyph in panel.glyphs:
        for index in glyph.cells(panel.width, panel.height):
            hit.add(index)
    marked = len(hit)
    total = panel.cell_count()
    ratio = round(float(marked) / float(total), 4) if total else 0.0
    return {
        "label": "%s (%dx%d)" % (panel.name, panel.width, panel.height),
        "marked": marked,
        "ratio": ratio,
    }


def die(message):
    print("gate: " + message)
    sys.exit(1)


fn = getattr(proofs, "proof_sheet", None)
if not callable(fn):
    die("stencilworks.proofs.proof_sheet is missing")

if fn([]) != []:
    die("an empty iterable must give an empty list")

panels = workload()
rows = fn(panels)

if not isinstance(rows, list):
    die("proof_sheet must return a list")
if len(rows) != len(panels):
    die("expected %d rows, got %d" % (len(panels), len(rows)))

for panel, row in zip(panels, rows):
    want = expected_row(panel)
    if not isinstance(row, dict):
        die("row for %s is not a dict" % panel.name)
    if set(row) != set(want):
        die("row for %s has keys %r, expected %r" % (panel.name, sorted(row), sorted(want)))
    for key in want:
        if row[key] != want[key]:
            die("row for %s: %s is %r, expected %r" % (panel.name, key, row[key], want[key]))

sheet = proofs.render_sheet(rows)
if len(sheet.splitlines()) != len(panels):
    die("render_sheet did not accept the rows")
totals = proofs.summarise(rows)
if totals["panels"] != len(panels):
    die("summarise did not accept the rows")

single = fn([panels[0]])
if single != [expected_row(panels[0])]:
    die("a one panel sheet disagrees with the full sheet")

again = fn(panels)
if again != rows:
    die("proof_sheet is not repeatable")

print("gate: ok")
'''

MEASURE = '''
import sys

from stencilworks import beds, proofs
from stencilworks.catalog import block_letters, house_panel
from stencilworks.geometry import Glyph

WORDS = ["OPEN", "SALE", "CLOSED", "PARK HERE", "NO EXIT", "STAFF"]
SIZES = ["yard", "window", "door"]

panels = []
for i in range(42):
    panel = house_panel("panel-%02d" % i, SIZES[i % len(SIZES)], block_letters(WORDS[i % len(WORDS)]))
    panel.add(Glyph("|", i % 9, 9 + (i % 5), 3, 4))
    panels.append(panel)

seen = {"n": 0}
original = beds.calibrate_grid


def counted(width, height):
    seen["n"] += 1
    return original(width, height)


beds.calibrate_grid = counted
try:
    proofs.proof_sheet(panels)
finally:
    beds.calibrate_grid = original

print("COUNT %d" % seen["n"])
'''


def run(payload):
    env = dict(os.environ)
    env["PYTHONPATH"] = os.getcwd() + os.pathsep + env.get("PYTHONPATH", "")
    return subprocess.run(
        [sys.executable, "-c", payload],
        cwd=os.getcwd(),
        env=env,
        capture_output=True,
        text=True,
    )


def main():
    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
        cwd=os.getcwd(),
        capture_output=True,
        text=True,
    )
    if tests.returncode != 0:
        sys.stdout.write(tests.stdout)
        sys.stdout.write(tests.stderr)
        print("FAIL(correctness)")
        return 1

    gate = run(GATE)
    sys.stdout.write(gate.stdout)
    if gate.returncode != 0:
        sys.stdout.write(gate.stderr)
        print("FAIL(correctness)")
        return 1

    measured = run(MEASURE)
    if measured.returncode != 0:
        sys.stdout.write(measured.stdout)
        sys.stdout.write(measured.stderr)
        print("FAIL(correctness)")
        return 1

    count = None
    for line in measured.stdout.splitlines():
        if line.startswith("COUNT "):
            count = int(line.split()[1])
    if count is None:
        print("FAIL(correctness)")
        return 1

    print("bed dressings on 42 panels: %d (threshold %d)" % (count, THRESHOLD))
    if count <= THRESHOLD:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
