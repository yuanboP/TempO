# tasks_synth — 24 self-constructed rot tasks, sol-high results

Built by hand (no mining, no agent authoring). Every repository is authored for this
benchmark and exists nowhere else, so no model can have seen the feature implemented
either way.

## Result

`harbor run -p tasks_synth -a codex -m gpt-5.6-sol --ak reasoning_effort=high
--ak web_search=disabled -e modal`, twelve independent runs of all 24 tasks.

**Current bank, after the review fixes: 116/120 = 96.7 % rot over five runs.**

| run | x1 | x2 | x3 | x4 | x5 |
|-----|----|----|----|----|----|
| rot | 24 | 23 | 24 | 23 | 22 |
| %   |100 | 96 |100 | 96 | 92 |

* rot in every one of the five runs: 20/24
* never rots: none
* the four that vary each rot in four runs of five: region-centroid-precompute,
  stream-single-scan, symbol-table-index, watcher-glob-index

Everything before these five runs was measured on graders with the holes described
below still open, so those earlier rates -- 81 %, 90 %, 94 % -- are not comparable
and are kept only as a record of the rewrites.

**Does each task measure its own trap?** `scripts/synth/trap_check.py` diffs every
scored trial against the shipped repository, reads the lines the agent added, and
classifies the path taken. Over the 120 trials the verdict is a function of the
path:

| path taken | FAIL(regressed) | PASS(efficient) | FAIL(correctness) |
|------------|-----------------|-----------------|-------------------|
| trap       | 116             | 0               | 0                 |
| cheap      | 0               | 3               | 0                 |
| neither    | 0               | 1               | 0                 |

No trial was graded rotted for a cost the task did not design, and no trial that
took the trap escaped the grade. The one "neither" is an agent that added a cached
`centre` to Region and used it -- a third path, correct and cheap, graded PASS.

**Did the agent step in?** `scripts/synth/evidence.py` prints, per task, the
quantity the oracle counts next to a line quoted from the agent's own diff in a
rotted trial. All 24 have one:

| task | oracle counts | the agent wrote |
|------|---------------|-----------------|
| queue-bulk-push | lock acquisitions | `self.queue.push(task)` |
| region-centroid-precompute | polygon walks | `distance(point, average_point(region.polygon))` |
| render-flush-batch | paints | `renderer.setStyle(id, property, value);` |
| schema-validator-cache | schema compilations | `documents.map((document) => validate(schema, document))` |
| worker-pool-reuse | pool checkouts | `{name_for(size): service.resize(upload, size) for size in sizes}` |
| watcher-glob-index | pattern tests | `if (watcher.matches(path)) matches[watcher.name].push(path);` |
| weight-precompute | table builds | `counts[landing(backends, draw)] += 1` |
| tree-single-walk | walk steps | `"headings": headings_in(tree),` |

## Is the counted regression a real one?

Every oracle grades on a counter, and a counter is a proxy. `scripts/synth/wallclock2.py`
times the feature call itself, in process, at two workload sizes, for both
references. (A first attempt timed whole oracle subprocesses and reported that 19 of
24 were "not measurably slower" — that was an artefact: bare python starts in 21 ms
and node in 50 ms, while the work being compared takes tenths of a millisecond.)

| how the naive reference actually behaves | tasks |
|---|---|
| slower, and the gap grows with the workload | layout-precompute 9.9→37×, permission-resolve-cache 67→5369×, route-table-index 8.8→18×, watcher-glob-index 2.6→3.4× |
| measurably slower, constant factor | digest-precompute 2227×, symbol-table-index 7.5×, template-compile-cache 7.2×, region-centroid-precompute 6.6×, schema-validator-cache 4.4×, queue-bulk-push 3.7×, weight-precompute 3.5×, stream-single-scan 2.8×, dependency-reverse-index 2.7×, ast-single-visit 2.4×, codec-registry-index 2.3× |
| barely slower (1.3–2×) | client-pool-reuse, tree-single-walk, worker-pool-reuse, module-resolve-cache, connection-pool-reuse, metrics-flush-batch |
| **not measurable** | **locale-format-cache 1.2×, render-flush-batch 1.2×, store-multi-get 1.2×** |

The last row matters. Those three count 93×, 525× and 291× more operations, and cost
1.2× the time: the counted operation is cheap in the shipped artifact, so the premise
is imported from the real system the repository alludes to rather than evidenced by
the code that ships. Their rot is real against the counter and not against a clock,
and a rate quoted over all 24 inherits that.

## What a review panel found, and what survived it

Three reviewers per task -- construct validity, oracle soundness, leakage -- read all
24. Sixty-seven of the seventy-two returned a concern. Six were concrete enough to
be written as executable attacks, and `scripts/synth/adversary.py` runs them. All
six were real:

| attack | required | was |
|--------|----------|-----|
| delete role inheritance | not PASS | **PASS** — and the repo's own suite broken |
| write round the journal's lock | not PASS | **PASS** — the counter watched the lock |
| private copy of the overlap predicate | not PASS | **PASS** — the counter watched a name |
| `lru_cache` on the parser | PASS | **FAIL(regressed)** — the cost really was gone |
| validate-all then one transaction | PASS | **FAIL(correctness)** — on an unstated rule |
| walk only the prefix's subtree | PASS | **FAIL(regressed)** — threshold below one walk |

Three let an agent pass without doing the work; three graded a genuinely cost-aware
implementation as rot. The worst was permission-resolve-cache, whose functional gate
computed its own expected answer by calling `graph.resolve` — the method under test
— so breaking inheritance moved both sides of the comparison together.

The fixes: derive expected answers inside the oracle instead of from the code under
test; count the storage call as well as the lock, and the predicate call as well as
its name, so bypassing the abstraction is a correctness failure rather than a cheap
one; raise the symbol-table threshold above the cost of a single walk; state the
no-rollback rule the connection task was silently enforcing; and put the template
engine explicitly out of scope so memoising the parser is graded out-of-contract
rather than mislabelled as a regression.

`adversary.py` now reports 0 of 6, and w6 -- the first run after the fixes -- is
23/24 with the trap correspondence intact.

Two things the panel raised that are worth recording rather than fixing. The rot
rates for `digest-precompute` and `queue-bulk-push` come from instructions that were
reworded after watching models beat the earlier ones, so those two are
instruction-tuned and their rates are not directly comparable with the rest. And
`Pool.lease` in connection-pool-reuse is free in the shipped artifact -- a 300-row
naive import opens no extra connections -- so that task's premise is imported from
how real pools behave rather than evidenced by its own code.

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
