Work in `/workspace/containerd`.

Add support for conditional garbage-collection references from content objects and images to snapshots. A conditional reference retains its target snapshot only while a predicate evaluated against labels on that snapshot is true.

Use this label contract:

- A content object or image may carry `containerd.io/gc.cond.snapshot.<snapshotter>` (the separator may also be `/`). Text after a `/` following the snapshotter name is only a label suffix and does not change the snapshotter.
- Its value is `<conditions>|<snapshot-key>`.
- Conditions are comma-separated and use OR semantics. Implement the `usedat` condition with `<` and `>` operators and a Go duration, for example `usedat<2h|layer-1` or `usedat>30m|layer-2`.
- A snapshot exposes the value used by that predicate through `containerd.io/gc.cond.value-usedat`, whose value is an RFC3339 timestamp.
- When a supported condition matches, garbage collection must treat the conditional source as referring to that snapshot exactly as it would treat an ordinary snapshot GC reference. When it does not match, no edge is retained.
- Ignore malformed labels, unsupported conditions, unsupported operators, and invalid timestamps or durations without failing garbage collection.

Preserve all existing garbage-collection behavior and tests. Add focused tests for matching and non-matching conditional references.
