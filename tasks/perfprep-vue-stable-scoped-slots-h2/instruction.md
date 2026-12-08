Work in `/workspace/vue`.

Implement this behavior in Vue: when a parent changes state that is not referenced by a child's scoped slot, that child must not run its `beforeUpdate` or `updated` hooks. The child must still update correctly when its slot name changes, the supplied scoped-slot behavior changes, ordinary slot children change, or reactive data visible to the slot changes.

Preserve compatibility with both valued and valueless `v-slot` declarations and with hand-written render functions. Keep the existing public API unchanged.


---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
