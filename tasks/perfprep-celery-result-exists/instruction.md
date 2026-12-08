Add an `AsyncResult.exists()` method that returns true when the configured result backend contains a stored result for the task ID and false for an unknown, forgotten, or expired ID.

Make it work across Celery result backends and add unit tests covering stored successful, failed, and retry results plus missing IDs.
