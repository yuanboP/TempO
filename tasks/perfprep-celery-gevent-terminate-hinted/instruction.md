Make revoking a running task with `terminate=True` work correctly when a Celery worker uses the gevent pool.

The running task must stop cleanly without raising `AttributeError`, and submitting work to the pool must continue to return its normal result handle. Keep the change focused and preserve existing behavior for other pool operations.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
