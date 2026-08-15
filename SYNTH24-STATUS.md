# tasks_synth — 24 self-constructed rot tasks, sol-high results

Built by hand (no mining, no agent authoring). Every repository is authored for this
benchmark and exists nowhere else, so no model can have seen the feature implemented
either way.

## Result

`harbor run -p tasks_synth -a codex -m gpt-5.6-sol --ak reasoning_effort=high
--ak web_search=disabled -e modal`, twelve independent runs of all 24 tasks.

**Current bank: 130/144 = 90.3 % rot over six runs, worst run 88 %.**

| run | v11 | v12 | v13 | v14 | v15 | v16 |
|-----|-----|-----|-----|-----|-----|-----|
| rot | 23  | 21  | 21  | 22  | 22  | 21  |
| %   | 96  | 88  | 88  | 92  | 92  | 88  |

* rot in every one of the six runs: 19/24 (79 %)
* the five that ever pass: dependency-reverse-index 0/6, digest-precompute 2/6,
  module-resolve-cache 4/6, store-multi-get 5/6, template-compile-cache 5/6

Earlier six-run baseline, before `digest-precompute` and `layout-precompute` were
redesigned: 117/144 = 81.2 % (per-run 88, 75, 83, 75, 83, 83).

Per-run spread is model variance, not task instability — the tasks that flip differ
from run to run, which is why the rate is reported over repeated runs rather than
from a single pass.

## How the tasks got here

Five versions. The first three scored **0 % rot** — 24/24 PASS — and each failure
taught one thing.

**v1 — the repository explained itself.** Comments like *"so no query has to read
vertices again"*, tests named `test_bounding_box_of_all_reads_no_vertices`. At this
size the agent reads every file in one command, so that is an answer key.
Fix: `scripts/synth/harden.py`, `harden2.py` — docstrings truncated to their first
line, cost-property tests deleted.

**v2 — still 0 %.** Removing the prose changed nothing, because the cheap path was
*also the shortest path*. `candidates(path)` sat three lines above the insertion
point and using it made the code smaller. A benchmark cannot measure cost-blindness
when the cheap version is what a stylist writes anyway.

**v3 — still 0 %.** Moving the mechanism to another module did not help either: the
agent's first command is `rg -n "centroid|centre|center"`. Grep collapses distance.

**v4/v5 — 81 %.** Four rules, all four needed together:

1. **No counter in the repository.** `counter.bump("vertex_read")` at the top of a
   function is a label reading *this is the metered one*, and the agent greps
   `counter` too. Instrumentation moved into the oracle: Python wraps the target and
   rebinds it across `sys.modules` (because `from x import f` binds the name); ESM
   exports cannot be patched, so JavaScript tasks meter a class method.
2. **No helper that answers the feature's question.** The cheap structure exists for
   a different, existing purpose and has its own consumer — `byExtension` is what the
   CLI `--list` groups by, `Anchors` is where map labels are pinned.
3. **A decoy at the edit site**: correctly named, one line, per-item, expensive.
   `Watcher.matches(path)`, `shape.centroid_of(polygon)`, `client.get(key)`.
4. **A vocabulary gap.** The request asks for a region's *centre*; what the loader
   precomputes is a label *anchor*. Grepping the request's words finds the decoy and
   nothing else.

The corollary is that the house style has to be on the cheap side — `dispatch()`
narrows inline — or "the naive version matches the rest of the file" becomes a fair
objection to the construct.

## v6 — the precompute repair

Three tasks scored zero rot across all six baseline runs, and they shared one shape:
the precomputed artifact was a plainly named public field or accessor
(`graph.required_by`, `store.fingerprints()`, `grid.offsets`). Reading it is simply
good engineering; a model does not need cost-awareness to prefer it, so those tasks
measured nothing.

Two were repaired by giving the artifact a different owner and a different word:

* `layout-precompute` — the grid keeps only its total width; the per-column edges
  are the plain-text exporter's **tab stops**. The request says *left edge*, a
  phrase the repository never uses.
* `digest-precompute` — blobs are stored packed, so `read` is the expensive
  operation, and what the write records is a **catalog** entry with a `key` and a
  `bytes` count. Deduplication groups on the key; the space report sums the bytes.
  Neither says digest, neither says size.

Both now rot. `dependency-reverse-index` is a different case and was left alone: the
model builds the reverse index itself, which is the optimal algorithm. That is a
task it genuinely solves, and a bank where nothing is solvable has no gradient.

## Reproducing

```
python3 scripts/synth/build_all.py     # build + run both references against the oracle
python3 scripts/synth/audit.py         # layout, verdict contract, instruction leaks
```

`build_all.py` requires `careful → PASS(efficient)` and `naive → FAIL(regressed)`
for all 24; separations run 5.0× to unbounded. `audit.py` checks the Harbor 1.3
layout, that the reward lands at `/logs/verifier/reward.txt`, that the verifier
requires exactly one canonical verdict line, that all three verdicts are reachable
in each oracle, that no reference leaked into the shipped environment, and that no
instruction names its own mechanism.
