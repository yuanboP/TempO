Work in `/workspace/celery`.

Update Celery Canvas composition so that a chain containing multiple explicit chords preserves every chord as a separate ordered step. This must work when chords are passed directly to `chain(...)`, when chords are added with `|`, and when two chains of chords are combined. All chords must still execute in their original order.

Keep the established behavior for an ordinary task placed after a chord: the task must continue to compose into that chord's body rather than becoming a separate top-level step.

Add focused tests for the new multi-chord behavior and the unchanged chord-then-task behavior. Do not change public APIs.
