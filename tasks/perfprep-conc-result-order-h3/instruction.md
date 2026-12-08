Update the result-collecting pools so that results are returned in the same order as their tasks were submitted, regardless of completion order.

This ordering guarantee applies to `ResultPool`, `ResultErrorPool`, and `ResultContextPool`. For error-returning tasks, preserve submission order among the results that are actually collected; `WithCollectErrored` must continue to control whether errored task values are included.

Keep the existing public API and all existing pool behavior intact.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
