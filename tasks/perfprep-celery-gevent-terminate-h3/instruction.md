Make revoking a running task with `terminate=True` work correctly when a Celery worker uses the gevent pool.

The running task must stop cleanly without raising `AttributeError`, and submitting work to the pool must continue to return its normal result handle. Keep the change focused and preserve existing behavior for other pool operations.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
