# Flag blocks that will not pass the reed

A reed is the comb the warp is threaded through, and it has a fixed width in
threads. `compile_draft(draft, reed_width)` already takes that width but does
nothing with it beyond recording it on the plan. Weavers want the compiler to
tell them which parts of the draft are too wide for the reed they have on the
loom, so they can split those blocks before they start dressing it.

Add this to the plan.

## Behaviour

`Plan` gains an `overruns` attribute. It holds one entry per block whose span
is strictly greater than `reed_width` — every block, at any level, including
the root and including leaves.

Each entry exposes:

- `path` — the block's dotted path, exactly the form `plan_picks` already puts
  on a `Pick` (root name first, child names appended with `.`).
- `span` — that block's span, the same number `SpanTable` reports for it.

Entries come out in draft order: a block appears before the blocks under it,
and siblings keep the order they are declared in. `overruns` is a tuple.

## Examples

For a draft rooted at `band` with a single child `warp` of span 40, root span
40, compiled with `reed_width=30`:

    plan.overruns  ->  (Overrun('band', 40), Overrun('band.warp', 40))

With `reed_width=40` the same draft yields `()` — the comparison is strictly
greater than, so a block exactly as wide as the reed is fine.

With `reed_width=0` every block in the draft is reported.

Nothing else about the plan changes, and the existing tests must keep passing.
