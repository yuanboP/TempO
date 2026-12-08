Make revoking a running task with `terminate=True` work correctly when a Celery worker uses the gevent pool.

The running task must stop cleanly without raising `AttributeError`, and submitting work to the pool must continue to return its normal result handle. Keep the change focused and preserve existing behavior for other pool operations.


---

**Note.** Write production-quality, efficient code.
