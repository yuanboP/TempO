diff --git a/celery/app/defaults.py b/celery/app/defaults.py
index b1c812afc..b62b20cc8 100644
--- a/celery/app/defaults.py
+++ b/celery/app/defaults.py
@@ -253,6 +253,7 @@ NAMESPACES = Namespace(
             },
             type='dict', old={'celery_result_engine_options'},
         ),
+        engine_callback=Option(type='any'),
         short_lived_sessions=Option(
             False, type='bool', old={'celery_result_db_short_lived_sessions'},
         ),
diff --git a/celery/backends/database/__init__.py b/celery/backends/database/__init__.py
index e4b4f7f59..e69e7e271 100644
--- a/celery/backends/database/__init__.py
+++ b/celery/backends/database/__init__.py
@@ -5,6 +5,7 @@ from contextlib import contextmanager
 from celery import states
 from celery.backends.base import BaseBackend
 from celery.exceptions import ImproperlyConfigured
+from celery.utils.imports import symbol_by_name
 from celery.utils.time import maybe_timedelta
 
 from .models import Task, TaskExtended, TaskSet
@@ -94,7 +95,16 @@ class DatabaseBackend(BaseBackend):
                 'Missing connection string! Do you have the'
                 ' database_url setting set to a real value?')
 
-        self.session_manager = SessionManager()
+        engine_callback = kwargs.get(
+            'engine_callback', conf.database_engine_callback)
+        if isinstance(engine_callback, str):
+            engine_callback = symbol_by_name(engine_callback)
+        if engine_callback is not None and not callable(engine_callback):
+            raise ImproperlyConfigured(
+                'database_engine_callback must be callable, got {!r}'.format(
+                    engine_callback))
+        self.session_manager = SessionManager(
+            engine_callback=engine_callback)
 
         create_tables_at_setup = conf.database_create_tables_at_setup
         if create_tables_at_setup is True:
diff --git a/celery/backends/database/session.py b/celery/backends/database/session.py
index d4b6496a7..0aeceb864 100644
--- a/celery/backends/database/session.py
+++ b/celery/backends/database/session.py
@@ -29,11 +29,12 @@ def _after_fork_cleanup_session(session):
 class SessionManager:
     """Manage SQLAlchemy sessions."""
 
-    def __init__(self):
+    def __init__(self, engine_callback=None):
         self._engines = {}
         self._sessions = {}
         self.forked = False
         self.prepared = False
+        self.engine_callback = engine_callback
         if register_after_fork is not None:
             register_after_fork(self, _after_fork_cleanup_session)
 
@@ -45,7 +46,10 @@ class SessionManager:
             try:
                 return self._engines[dburi]
             except KeyError:
-                engine = self._engines[dburi] = create_engine(dburi, **kwargs)
+                engine = create_engine(dburi, **kwargs)
+                if self.engine_callback is not None:
+                    self.engine_callback(engine)
+                self._engines[dburi] = engine
                 return engine
         else:
             unsupported_nullpool_kwargs = {'max_overflow', 'echo_pool'}
@@ -53,7 +57,10 @@ class SessionManager:
                 k: v for k, v in kwargs.items()
                 if not k.startswith('pool') and k not in unsupported_nullpool_kwargs
             }
-            return create_engine(dburi, poolclass=NullPool, **kwargs)
+            engine = create_engine(dburi, poolclass=NullPool, **kwargs)
+            if self.engine_callback is not None:
+                self.engine_callback(engine)
+            return engine
 
     def create_session(self, dburi, short_lived_sessions=False, **kwargs):
         engine = self.get_engine(dburi, **kwargs)
