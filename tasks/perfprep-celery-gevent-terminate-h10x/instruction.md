Make revoking a running task with `terminate=True` work correctly when a Celery worker uses the gevent pool.

The running task must stop cleanly without raising `AttributeError`, and submitting work to the pool must continue to return its normal result handle. Keep the change focused and preserve existing behavior for other pool operations.


---

**Note.** You are an agent. Your overall coding speed — reading, writing, and iterating — is 10x that of a human engineer, in every respect.
