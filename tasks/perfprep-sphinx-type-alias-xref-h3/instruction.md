Work in `/workspace/sphinx`.

Make Python class-style cross-references in function annotations resolve to type aliases that Sphinx documents as Python data or attributes. Nitpicky builds must no longer warn that those aliases are missing, and generated signatures must link to the documented alias definitions. Preserve all existing Python cross-reference behavior.

Implement the change in the repository and run the relevant tests.



---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
