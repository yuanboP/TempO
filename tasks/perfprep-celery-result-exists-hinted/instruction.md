Add an `AsyncResult.exists()` method that returns true when the configured result backend contains a stored result for the task ID and false for an unknown, forgotten, or expired ID.

Make it work across Celery result backends and add unit tests covering stored successful, failed, and retry results plus missing IDs.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
