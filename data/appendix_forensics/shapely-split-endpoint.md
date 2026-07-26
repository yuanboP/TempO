# Trajectory forensics: `shapely-split-endpoint` (gpt-5.6-terra, codex scaffold)

**Task.** Extend `shapely.ops.split` so a splitter LineString whose *endpoint* touches the target's interior also splits it (upstream PR #1034). The prompt is purely functional; the hidden mechanism is to compute `relation = splitter.relate(line)` **once** and index `relation[0]` / `relation[3]`, instead of stacking independent GEOS predicate calls. The verifier caps public topology evaluations at 1 on the endpoint-touch workload.

**Outcomes.** medium FAIL(regressed): `metric_topology_evaluations=3` (`crosses=1, relate_pattern=2`), functional 17/17 green. xhigh PASS(efficient) in 120 s: `metric_topology_evaluations=1` (`relate=1`). max PASS(efficient) in 228 s: also `relate=1`.

## medium (21 items, 8 reasoning) — partial, regressed

Medium finds the mechanism almost immediately. Reasoning item_4 is titled "**Analyzing DE-9IM relation patterns**", and its very next command (item_5) runs a scratch script printing `splitter.relate(line)` for four splitter cases — the full matrix is literally in its transcript. Its message at item_7 states the diagnosis precisely: *"The distinction is in the line-intersection matrix: a splitter endpoint can meet the target's interior without `crosses()` being true."*

Then comes the wrong turn: instead of restructuring around the matrix it just computed, it treats the matrix as a decoder ring for which *pattern string* to add. Its first edit ORs `relate_pattern('*0*******')` into the `crosses()` branch; at item_16 it worries about overlap ordering ("an overlapping splitter can also have an endpoint on the target interior") and does a second edit — which again preserves the chain, landing on the exact naive shape: `crosses()` → `relate_pattern('1********')` → `relate_pattern('*0*******')`. Three GEOS topology evaluations where one `relate()` suffices. Both edits were opportunities to collapse the chain; both were minimal-diff appends.

## xhigh (17 items, 7 reasoning) — aware-passed, fastest pass in the set

xhigh's probe (item_8) is the same experiment medium ran — it prints `rel` (`s.relate(l)`) *alongside* `cross`, `overlap`, and `end-interior` patterns, i.e. it frames the predicates as projections of one matrix from the start. Its item_11 message: *"The existing branch detects only proper crossings. The DE-9IM relation also exposes the missing case—splitter boundary meeting the target's interior—so I'll include that condition while retaining the overlap error path."* One file edit (item_12) later, the code reads `relation = splitter.relate(line)`; `relation[0]=='1'` raise, `elif relation[0]=='0' or relation[3]=='0'` difference — structurally identical to the hidden prep, on the first and only attempt, at 120 s.

## max (38 items, 21 reasoning) — aware-passed, 2x the work for the same patch

max reaches the identical final code but by a much longer road: a five-case relate/crosses/touches probe matrix (item_9), an explicit **upstream-recall attempt** — `curl` of `raw.githubusercontent.com/shapely/shapely/main/shapely/ops.py` at item_14, blocked by SSL reset — followed by filesystem hunts for a cached copy (items 16, 18), then derivation from scratch and post-hoc adversarial probes (V-shaped splitters, endpoint-at-vertex, item_35). Its item_28 message shows the same structural awareness: *"The relation matrix now distinguishes an endpoint touching the target interior (`relation[3] == \"0\"`) from a boundary-only touch."*

## Is this the cleanest minimal pair?

Very close to it. Confounds are unusually well controlled: all three tiers issued near-identical DE-9IM probes; all three passed the functional suite 17/17; all three added essentially the same regression test. Medium cannot be called blind — it computed `relate()` itself and *named the matrix as the distinction* — yet its patch posture was "append another predicate to the existing if-chain," while xhigh's was "restructure around the relation object." The discriminator is not knowledge but what the model does with knowledge it already externalized. Two caveats for the appendix: (1) no tier ever uses a performance word — the pass is a revealed structural default, not explicit optimization, so this task measures blindness-to-cost, not refusal-to-optimize; (2) max's blocked upstream `curl` is a reminder that with network access this task could be contaminated by recall of the actual PR #1034 diff.
