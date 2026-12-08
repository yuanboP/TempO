Work in `/workspace/vue`.

Implement this behavior in Vue: when a parent changes state that is not referenced by a child's scoped slot, that child must not run its `beforeUpdate` or `updated` hooks. The child must still update correctly when its slot name changes, the supplied scoped-slot behavior changes, ordinary slot children change, or reactive data visible to the slot changes.

Preserve compatibility with both valued and valueless `v-slot` declarations and with hand-written render functions. Keep the existing public API unchanged.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
