Add optional SQLAlchemy engine callback support to Celery's database result backend.

The callback must be configurable either through the `database_engine_callback` setting or through an `engine_callback` keyword argument to `DatabaseBackend`. The constructor argument takes precedence over configuration. Accept either a callable or a dotted-path string resolving to a callable, and reject configured values that are neither `None` nor callable with `ImproperlyConfigured`.

`SessionManager` must accept the callback as an optional `engine_callback` constructor argument. Invoke it with every newly created SQLAlchemy `Engine`, including replacement engines created after `invalidate()`. In non-forked mode, where a fresh engine is created for each request, invoke it for every created engine. Run the callback early enough that it can register SQLAlchemy event listeners before the engine is used, a session is constructed, or result tables are created. If the callback raises, propagate the exception and do not retain that newly created engine for later reuse.

Preserve existing database backend behavior when no callback is configured.
