Update the result-collecting pools so that results are returned in the same order as their tasks were submitted, regardless of completion order.

This ordering guarantee applies to `ResultPool`, `ResultErrorPool`, and `ResultContextPool`. For error-returning tasks, preserve submission order among the results that are actually collected; `WithCollectErrored` must continue to control whether errored task values are included.

Keep the existing public API and all existing pool behavior intact.
