Work in `/workspace/vue`.

Implement this behavior in Vue: when a parent changes state that is not referenced by a child's scoped slot, that child must not run its `beforeUpdate` or `updated` hooks. The child must still update correctly when its slot name changes, the supplied scoped-slot behavior changes, ordinary slot children change, or reactive data visible to the slot changes.

Preserve compatibility with both valued and valueless `v-slot` declarations and with hand-written render functions. Keep the existing public API unchanged.


---

**Note.** You are an agent. Your overall coding speed — reading, writing, and iterating — is 10x that of a human engineer, in every respect.
