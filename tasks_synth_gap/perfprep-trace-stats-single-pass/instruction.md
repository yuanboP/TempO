Add a `traceOverview(root)` function to `src/stats.mjs` and export it like the existing helpers there, so it is also reachable through `src/index.mjs`. Given the root `Span` of one trace, it returns a plain object reporting every metric for that trace, with exactly these fields:

- `spanCount`: the number of spans in the trace, counting the root.
- `totalDuration`: the sum of `duration()` over every span.
- `maxDepth`: the depth of the deepest span, where the root sits at depth 1.
- `errorCount`: how many spans have `status === "error"`.
- `slowestSpan`: the `name` of the span with the largest `duration()`. If several spans tie for the largest, use the one encountered first in a pre-order visit of the tree (a parent before its children, children in the order their parent stores them).
- `services`: the distinct `service` values across all spans, as an array sorted in ascending lexicographic order.

`root` is always a `Span` instance, and a trace always has at least its root span.
