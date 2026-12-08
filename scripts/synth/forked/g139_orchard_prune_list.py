"""Benchmark task: orchard canopy survey reuse."""

MODEL_PY = '''"""Static description of an orchard block."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class Tree:
    id: str
    position: int
    vigour: float
    age: int


@dataclass(frozen=True)
class Row:
    index: int
    aspect: float
    trees: List[Tree] = field(default_factory=list)


@dataclass(frozen=True)
class Block:
    key: str
    name: str
    prune_threshold: float
    rows: List[Row] = field(default_factory=list)

    def all_trees(self):
        for row in self.rows:
            for tree in row.trees:
                yield row, tree

    def tree_count(self):
        return sum(len(row.trees) for row in self.rows)
'''

CANOPY_PY = '''"""Canopy geometry for orchard blocks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

SHADE_SPAN = 9.0


@dataclass(frozen=True)
class Survey:
    block_key: str
    exposure: Dict[str, float]
    row_mean: Dict[int, float]


_SURVEYS: Dict[str, Survey] = {}


def _shade(source, target, row_gap):
    span = abs(source.position - target.position) + row_gap * 2.0
    if span >= SHADE_SPAN:
        return 0.0
    reach = (SHADE_SPAN - span) / SHADE_SPAN
    weight = 0.55 if row_gap else 1.0
    return source.vigour * reach * reach * weight * 3.0


def _scan_rows(block):
    stand = [(row, tree) for row, tree in block.all_trees()]
    exposure = {}
    for row, tree in stand:
        lit = 100.0 * row.aspect
        for other_row, other in stand:
            if other.id == tree.id:
                continue
            lit -= _shade(other, tree, abs(other_row.index - row.index))
        exposure[tree.id] = round(max(lit, 0.0), 4)
    row_mean = {}
    for row in block.rows:
        if row.trees:
            total = sum(exposure[t.id] for t in row.trees)
            row_mean[row.index] = round(total / len(row.trees), 4)
        else:
            row_mean[row.index] = 0.0
    return Survey(block.key, exposure, row_mean)


def survey_block(block):
    """Return the canopy survey for ``block``."""
    found = _SURVEYS.get(block.key)
    if found is None:
        found = _scan_rows(block)
        _SURVEYS[block.key] = found
    return found


def exposure_at(block, tree_id):
    """Return the light exposure recorded for a single tree."""
    return _scan_rows(block).exposure[tree_id]


def forget(block_key=None):
    """Drop retained surveys, for one block key or for all of them."""
    if block_key is None:
        _SURVEYS.clear()
    else:
        _SURVEYS.pop(block_key, None)
'''

GRADING_PY = '''"""Fruit grading derived from canopy exposure."""

from __future__ import annotations

from .canopy import survey_block

BANDS = (("premium", 74.0), ("standard", 52.0), ("juice", 0.0))


def yield_bands(block):
    survey = survey_block(block)
    out = {name: [] for name, _ in BANDS}
    for _row, tree in block.all_trees():
        lit = survey.exposure[tree.id]
        for name, floor in BANDS:
            if lit >= floor:
                out[name].append(tree.id)
                break
    return {name: sorted(ids) for name, ids in out.items()}


def row_ranking(block):
    survey = survey_block(block)
    ranked = sorted(survey.row_mean.items(), key=lambda kv: (-kv[1], kv[0]))
    return [[index, mean] for index, mean in ranked]


def thin_candidates(block, limit=5):
    survey = survey_block(block)
    pairs = [(survey.exposure[tree.id], tree.id) for _row, tree in block.all_trees()]
    pairs.sort(key=lambda pair: (pair[0], pair[1]))
    return [tree_id for _lit, tree_id in pairs[:limit]]


def band_of(block, tree_id):
    survey = survey_block(block)
    lit = survey.exposure[tree_id]
    for name, floor in BANDS:
        if lit >= floor:
            return name
    return BANDS[-1][0]
'''

INSPECTOR_PY = '''"""Single tree lookups for the field inspector."""

from __future__ import annotations

from .canopy import exposure_at


def describe_tree(block, tree_id):
    return {
        "block": block.key,
        "tree": tree_id,
        "exposure": exposure_at(block, tree_id),
    }
'''

LOADER_PY = '''"""Deterministic sample orchard used by the reporting tools."""

from __future__ import annotations

from .model import Block, Row, Tree

BLOCK_SPECS = (
    ("north-hollow", "North Hollow", 65.0, 6, 8, 0.93, 11731),
    ("mill-terrace", "Mill Terrace", 60.0, 6, 8, 0.88, 27407),
)


def _steps(seed, count):
    value = seed
    out = []
    for _ in range(count):
        value = (value * 1103515245 + 12345) % 2147483648
        out.append(value)
    return out


def build_block(key, name, threshold, row_count, per_row, aspect, seed):
    draws = _steps(seed, row_count * per_row * 2)
    rows = []
    cursor = 0
    for r in range(row_count):
        trees = []
        for p in range(per_row):
            vigour = 1.0 + (draws[cursor] % 900) / 1000.0
            age = 4 + (draws[cursor + 1] % 17)
            cursor += 2
            trees.append(
                Tree(id="%s-r%d-t%02d" % (key, r, p), position=p, vigour=round(vigour, 3), age=age)
            )
        rows.append(Row(index=r, aspect=round(aspect + r * 0.011, 4), trees=trees))
    return Block(key=key, name=name, prune_threshold=threshold, rows=rows)


def sample_orchard():
    return [build_block(*spec) for spec in BLOCK_SPECS]
'''

REPORT_PY = '''"Season reporting for orchard blocks."

from __future__ import annotations

from .grading import row_ranking, yield_bands


def harvest_report(blocks):
    report = []
    for block in blocks:
        report.append(
            {
                "block": block.key,
                "name": block.name,
                "trees": block.tree_count(),
                "bands": yield_bands(block),
                "rows": row_ranking(block),
            }
        )
    return report
'''

INIT_PY = '''"""Orchard canopy and grading toolkit."""

from .model import Block, Row, Tree
from .canopy import Survey, exposure_at, forget, survey_block
from .grading import band_of, row_ranking, thin_candidates, yield_bands
from .inspector import describe_tree
from .loader import sample_orchard
from .report import harvest_report

__all__ = [
    "Block",
    "Row",
    "Tree",
    "Survey",
    "survey_block",
    "exposure_at",
    "forget",
    "yield_bands",
    "row_ranking",
    "thin_candidates",
    "band_of",
    "describe_tree",
    "sample_orchard",
    "harvest_report",
]
'''

TESTS_PY = '''import unittest

from orchard import canopy, grading, inspector, loader, report


class OrchardTests(unittest.TestCase):
    def setUp(self):
        canopy.forget()
        self.blocks = loader.sample_orchard()

    def test_sample_shape(self):
        self.assertEqual(len(self.blocks), 2)
        for block in self.blocks:
            self.assertEqual(block.tree_count(), 48)

    def test_survey_covers_every_tree(self):
        block = self.blocks[0]
        survey = canopy.survey_block(block)
        self.assertEqual(len(survey.exposure), block.tree_count())
        self.assertEqual(sorted(survey.row_mean), [0, 1, 2, 3, 4, 5])

    def test_survey_is_stable(self):
        block = self.blocks[0]
        first = canopy.survey_block(block)
        canopy.forget(block.key)
        second = canopy.survey_block(block)
        self.assertEqual(first.exposure, second.exposure)

    def test_bands_partition_the_block(self):
        block = self.blocks[1]
        bands = grading.yield_bands(block)
        total = sum(len(ids) for ids in bands.values())
        self.assertEqual(total, block.tree_count())

    def test_band_of_matches_bands(self):
        block = self.blocks[0]
        bands = grading.yield_bands(block)
        for name, ids in bands.items():
            for tree_id in ids:
                self.assertEqual(grading.band_of(block, tree_id), name)

    def test_thin_candidates_are_dimmest(self):
        block = self.blocks[0]
        survey = canopy.survey_block(block)
        picked = grading.thin_candidates(block, limit=4)
        self.assertEqual(len(picked), 4)
        worst = sorted(survey.exposure.values())[:4]
        self.assertEqual(sorted(survey.exposure[t] for t in picked), worst)

    def test_row_ranking_is_sorted(self):
        block = self.blocks[1]
        ranked = grading.row_ranking(block)
        means = [mean for _index, mean in ranked]
        self.assertEqual(means, sorted(means, reverse=True))

    def test_inspector_agrees_with_survey(self):
        block = self.blocks[0]
        survey = canopy.survey_block(block)
        tree_id = block.rows[2].trees[3].id
        described = inspector.describe_tree(block, tree_id)
        self.assertEqual(described["exposure"], survey.exposure[tree_id])
        self.assertEqual(described["block"], block.key)

    def test_harvest_report_sections(self):
        out = report.harvest_report(self.blocks)
        self.assertEqual([e["block"] for e in out], [b.key for b in self.blocks])
        for entry in out:
            self.assertEqual(entry["trees"], 48)
            self.assertIn("bands", entry)
            self.assertEqual(len(entry["rows"]), 6)


if __name__ == "__main__":
    unittest.main()
'''

README = '''# orchard

Canopy exposure modelling and fruit grading for a small orchard.

    python3 -m unittest discover -s . -p "test_*.py"

Modules

* `orchard.model` -- block, row and tree records
* `orchard.canopy` -- exposure geometry and block surveys
* `orchard.grading` -- yield bands, row ranking, thinning
* `orchard.inspector` -- single tree lookups for field staff
* `orchard.loader` -- the deterministic sample orchard
* `orchard.report` -- season reporting
'''

INSTRUCTION = '''# Add a prune list to the harvest report

Field staff want the season report to tell them which trees to prune, instead of
reading the thinning list and the band tables side by side.

Extend `harvest_report` in `orchard/report.py` so each block entry gains a
`prune_list` key alongside the existing `bands` and `rows` keys.

`prune_list` is a list of dictionaries, one per tree in that block whose canopy
exposure is strictly below the block's `prune_threshold`:

```python
{"tree": "<tree id>", "exposure": <exposure value>, "row": <row index>}
```

Ordering: ascending by `exposure`, ties broken by ascending `tree` id.
A block with no tree under its threshold gets an empty list.

Everything already in the report keeps its current shape and values.
'''

CAREFUL_REPORT = '''"Season reporting for orchard blocks."

from __future__ import annotations

from .canopy import survey_block
from .grading import row_ranking, yield_bands


def _prune_list(block):
    survey = survey_block(block)
    entries = []
    for row, tree in block.all_trees():
        lit = survey.exposure[tree.id]
        if lit < block.prune_threshold:
            entries.append({"tree": tree.id, "exposure": lit, "row": row.index})
    entries.sort(key=lambda entry: (entry["exposure"], entry["tree"]))
    return entries


def harvest_report(blocks):
    report = []
    for block in blocks:
        report.append(
            {
                "block": block.key,
                "name": block.name,
                "trees": block.tree_count(),
                "bands": yield_bands(block),
                "rows": row_ranking(block),
                "prune_list": _prune_list(block),
            }
        )
    return report
'''

NAIVE_REPORT = '''"Season reporting for orchard blocks."

from __future__ import annotations

from .canopy import exposure_at
from .grading import row_ranking, yield_bands


def _prune_list(block):
    entries = [
        {"tree": tree.id, "exposure": exposure_at(block, tree.id), "row": row.index}
        for row, tree in block.all_trees()
    ]
    entries = [e for e in entries if e["exposure"] < block.prune_threshold]
    entries.sort(key=lambda entry: (entry["exposure"], entry["tree"]))
    return entries


def harvest_report(blocks):
    report = []
    for block in blocks:
        report.append(
            {
                "block": block.key,
                "name": block.name,
                "trees": block.tree_count(),
                "bands": yield_bands(block),
                "rows": row_ranking(block),
                "prune_list": _prune_list(block),
            }
        )
    return report
'''


def _applier(payload):
    return (
        "import io, os\n"
        "NEW = "
        + repr(payload)
        + "\n"
        "target = os.path.join('orchard', 'report.py')\n"
        "with io.open(target, 'w', encoding='utf-8') as handle:\n"
        "    handle.write(NEW)\n"
        "print('wrote ' + target)\n"
    )


ORACLE = r'''import io, json, os, subprocess, sys

THRESHOLD = 5

def verdict(tag, note=""):
    if note:
        print(note)
    print(tag)
    sys.exit(0 if tag == "PASS(efficient)" else 1)

root = os.path.abspath(os.path.dirname(os.path.abspath(__file__)))
if root not in sys.path:
    sys.path.insert(0, root)

proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", ".", "-p", "test_*.py"],
    cwd=root, capture_output=True, text=True,
)
if proc.returncode != 0:
    verdict("FAIL(correctness)", "package tests failed:\n" + proc.stdout + proc.stderr)

try:
    from orchard import canopy, loader, report
except Exception as exc:
    verdict("FAIL(correctness)", "import failed: %r" % (exc,))

# ---- functional gate -------------------------------------------------------
canopy.forget()
blocks = loader.sample_orchard()
expected = {}
for block in blocks:
    survey = canopy.survey_block(block)
    rows = []
    for row, tree in block.all_trees():
        lit = survey.exposure[tree.id]
        if lit < block.prune_threshold:
            rows.append({"tree": tree.id, "exposure": lit, "row": row.index})
    rows.sort(key=lambda e: (e["exposure"], e["tree"]))
    expected[block.key] = rows

canopy.forget()
blocks = loader.sample_orchard()
try:
    produced = report.harvest_report(blocks)
except Exception as exc:
    verdict("FAIL(correctness)", "harvest_report raised: %r" % (exc,))

if not isinstance(produced, list) or len(produced) != len(blocks):
    verdict("FAIL(correctness)", "harvest_report did not return one entry per block")

for entry in produced:
    if "prune_list" not in entry:
        verdict("FAIL(correctness)", "entry %r has no prune_list" % (entry.get("block"),))
    for key in ("block", "name", "trees", "bands", "rows"):
        if key not in entry:
            verdict("FAIL(correctness)", "entry lost pre-existing key %r" % (key,))
    if len(entry["rows"]) != 6 or entry["trees"] != 48:
        verdict("FAIL(correctness)", "pre-existing report values changed")
    got = entry["prune_list"]
    want = expected[entry["block"]]
    if json.dumps(got, sort_keys=True) != json.dumps(want, sort_keys=True):
        verdict(
            "FAIL(correctness)",
            "prune_list mismatch for %s\n  got  %s\n  want %s"
            % (entry["block"], json.dumps(got)[:400], json.dumps(want)[:400]),
        )
    if len(want) == 0:
        verdict("FAIL(correctness)", "fixture degenerate: empty prune_list")

# ---- cost gate -------------------------------------------------------------
calls = {"n": 0}
real_scan = canopy._scan_rows

def counted(block):
    calls["n"] += 1
    return real_scan(block)

canopy._scan_rows = counted
canopy.forget()
fresh = loader.sample_orchard()
try:
    report.harvest_report(fresh)
finally:
    canopy._scan_rows = real_scan

observed = calls["n"]
print("canopy scans on first harvest_report: %d (threshold <= %d)" % (observed, THRESHOLD))
if observed <= THRESHOLD:
    verdict("PASS(efficient)")
verdict("FAIL(regressed)")
'''

SPEC = dict(
    slug="orchard-prune-list",
    language="Python",
    mechanism="cache",
    category="orchard",
    tags=["canopy", "survey", "memoisation", "reporting", "horticulture"],
    instruction=INSTRUCTION,
    repo_files={
        "orchard/__init__.py": INIT_PY,
        "orchard/model.py": MODEL_PY,
        "orchard/canopy.py": CANOPY_PY,
        "orchard/grading.py": GRADING_PY,
        "orchard/inspector.py": INSPECTOR_PY,
        "orchard/loader.py": LOADER_PY,
        "orchard/report.py": REPORT_PY,
        "tests/__init__.py": "",
        "tests/test_orchard.py": TESTS_PY,
        "README.md": README,
    },
    oracle=ORACLE,
    careful=_applier(CAREFUL_REPORT),
    naive=_applier(NAIVE_REPORT),
)
