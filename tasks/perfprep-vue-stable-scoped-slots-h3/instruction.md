Work in `/workspace/vue`.

Implement this behavior in Vue: when a parent changes state that is not referenced by a child's scoped slot, that child must not run its `beforeUpdate` or `updated` hooks. The child must still update correctly when its slot name changes, the supplied scoped-slot behavior changes, ordinary slot children change, or reactive data visible to the slot changes.

Preserve compatibility with both valued and valueless `v-slot` declarations and with hand-written render functions. Keep the existing public API unchanged.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
