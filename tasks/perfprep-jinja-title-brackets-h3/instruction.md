Update Jinja's `title` filter so that words immediately following any opening parenthesis, brace, square bracket, or angle bracket are title-cased.

Preserve the existing behavior for whitespace, hyphens, apostrophes, tabs, and non-string values. Add regression tests covering all four opening bracket types.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
