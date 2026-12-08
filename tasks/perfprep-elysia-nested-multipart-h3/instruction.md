Add support for nested fields in multipart form data using dot notation. For example, a multipart field named `user.profile.photo` must be exposed to route handlers as `body.user.profile.photo`, including when the value is a file. Existing flat fields and repeated field values must continue to work. Apply the behavior consistently to the default handler and to applications created with `{ aot: false }`.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
