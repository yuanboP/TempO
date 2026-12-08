#!/usr/bin/env python3
import gc
import importlib
import json
import multiprocessing
import os
import statistics
import sys
import tempfile
import time
import traceback
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

REPO = Path(os.environ.get("REPO_DIR", "/workspace/celery"))
if not (REPO / "celery").is_dir():
    REPO = Path.cwd()
sys.path.insert(0, str(REPO))

from celery import Celery
from celery.backends.database import DatabaseBackend
from celery.backends.database import session as session_module
from celery.backends.database.session import SessionManager
from celery.exceptions import ImproperlyConfigured


class CorrectnessFailure(AssertionError):
    pass


class FakeEngine:
    def __init__(self, serial, hash_counter=None):
        self.serial = serial
        self.disposed = False
        self.hash_counter = hash_counter

    def dispose(self):
        self.disposed = True

    def __hash__(self):
        if self.hash_counter is not None:
            self.hash_counter[0] += 1
        return object.__hash__(self)


class EngineFactory:
    def __init__(self, hash_counter=None, order=None):
        self.engines = []
        self.hash_counter = hash_counter
        self.order = order

    def __call__(self, dburi, **kwargs):
        if self.order is not None:
            self.order.append("create_engine")
        engine = FakeEngine(len(self.engines), self.hash_counter)
        self.engines.append(engine)
        return engine


def check(condition, message):
    if not condition:
        raise CorrectnessFailure(message)


@contextmanager
def mocked_sqlalchemy(factory, sessionmaker=None):
    if sessionmaker is None:
        sessionmaker = lambda **kwargs: object()
    with patch.object(session_module, "create_engine", side_effect=factory), \
            patch.object(session_module, "sessionmaker", side_effect=sessionmaker):
        yield


def fresh_app():
    app = Celery("engine-callback-oracle", set_as_current=False)
    app.conf.update(
        database_url="sqlite://",
        database_create_tables_at_setup=False,
    )
    return app


def run_after_real_fork(manager, operation):
    context = multiprocessing.get_context("fork")
    receive, send = context.Pipe(duplex=False)

    def child_target():
        try:
            send.send((True, operation(manager)))
        except Exception:
            send.send((False, traceback.format_exc()))
        finally:
            send.close()

    process = context.Process(target=child_target)
    process.start()
    send.close()
    try:
        success, payload = receive.recv()
    finally:
        receive.close()
        process.join(30)
    if process.is_alive():
        process.kill()
        process.join()
        raise CorrectnessFailure("forked behavior check timed out")
    if process.exitcode != 0:
        raise CorrectnessFailure(f"forked behavior process exited with {process.exitcode}")
    if not success:
        raise CorrectnessFailure("forked behavior check failed:\n" + payload)
    return payload


def test_session_manager_lifecycle():
    callback_engines = []
    factory = EngineFactory()
    manager = SessionManager(engine_callback=callback_engines.append)

    def operation(forked_manager):
        first_engine, first_session = forked_manager.create_session("db://one")
        cached_engine, cached_session = forked_manager.create_session("db://one")
        check(first_engine is cached_engine, "forked mode did not reuse the cached engine")
        check(first_session is cached_session, "forked mode did not preserve session reuse")
        check(callback_engines == [first_engine], "callback did not run exactly once for a cached engine")
        forked_manager.invalidate("db://one")
        replacement, _ = forked_manager.create_session("db://one")
        check(replacement is not first_engine, "invalidate() did not force a replacement engine")
        check(callback_engines == [first_engine, replacement], "replacement engine did not receive one callback")
        check(first_engine.disposed, "invalidate() did not dispose the old engine")
        return None

    with mocked_sqlalchemy(factory):
        run_after_real_fork(manager, operation)

def test_nonforked_and_no_callback():
    factory = EngineFactory()
    seen = []
    manager = SessionManager(engine_callback=seen.append)
    with mocked_sqlalchemy(factory):
        first, _ = manager.create_session("db://fresh")
        second, _ = manager.create_session("db://fresh")
    check(first is not second, "non-forked mode did not create fresh engines")
    check(seen == [first, second], "non-forked callback did not run for every engine")

    no_callback_factory = EngineFactory()
    no_callback = SessionManager()

    def default_operation(forked_manager):
        one, _ = forked_manager.create_session("db://default")
        two, _ = forked_manager.create_session("db://default")
        check(one is two and len(no_callback_factory.engines) == 1,
              "default behavior changed when no callback is configured")
        return None

    with mocked_sqlalchemy(no_callback_factory):
        run_after_real_fork(no_callback, default_operation)


def test_callback_order_and_failure_cleanup():
    order = []
    factory = EngineFactory(order=order)

    def callback(engine):
        order.append("callback")

    def make_session(**kwargs):
        order.append("sessionmaker")
        return object()

    manager = SessionManager(engine_callback=callback)

    def order_operation(forked_manager):
        forked_manager.create_session("db://order")
        check(order == ["create_engine", "callback", "sessionmaker"],
              f"callback ran too late: {order!r}")

    with mocked_sqlalchemy(factory, make_session):
        run_after_real_fork(manager, order_operation)

    failure_factory = EngineFactory()
    attempts = []

    def fail_once(engine):
        attempts.append(engine)
        if len(attempts) == 1:
            raise RuntimeError("callback failure sentinel")

    failing = SessionManager(engine_callback=fail_once)

    def failure_operation(forked_manager):
        try:
            forked_manager.get_engine("db://failure")
        except RuntimeError as exc:
            check(str(exc) == "callback failure sentinel", "callback exception changed")
        else:
            raise CorrectnessFailure("callback exception was not propagated")
        replacement = forked_manager.get_engine("db://failure")
        check(len(attempts) == 2, "failed engine was retained and callback was not retried")
        check(replacement is attempts[1] and replacement is not attempts[0],
              "failed engine was retained for later reuse")

    with mocked_sqlalchemy(failure_factory):
        run_after_real_fork(failing, failure_operation)


def dotted_callback(engine):
    return engine


def test_backend_configuration():
    configured = lambda engine: engine
    explicit = lambda engine: None

    app = fresh_app()
    app.conf.database_engine_callback = configured
    backend = DatabaseBackend(app=app, url="sqlite://")
    check(backend.session_manager.engine_callback is configured,
          "database_engine_callback was not passed to SessionManager")

    backend = DatabaseBackend(app=app, url="sqlite://", engine_callback=explicit)
    check(backend.session_manager.engine_callback is explicit,
          "constructor engine_callback did not override configuration")

    app = fresh_app()
    app.conf.database_engine_callback = "oracle:dotted_callback"
    backend = DatabaseBackend(app=app, url="sqlite://")
    imported = importlib.import_module("oracle").dotted_callback
    check(backend.session_manager.engine_callback is imported,
          "dotted-path callback was not resolved")

    for source, value in (("configuration", 42), ("constructor", object())):
        app = fresh_app()
        kwargs = {}
        if source == "configuration":
            app.conf.database_engine_callback = value
        else:
            app.conf.database_engine_callback = configured
            kwargs["engine_callback"] = value
        try:
            DatabaseBackend(app=app, url="sqlite://", **kwargs)
        except ImproperlyConfigured:
            pass
        else:
            raise CorrectnessFailure(f"invalid {source} callback was accepted")


def benchmark_cached_lookup():
    hash_counter = [0]
    factory = EngineFactory(hash_counter=hash_counter)
    seen = set()
    manager = SessionManager(engine_callback=seen.add)

    def operation(forked_manager):
        forked_manager.get_engine("db://benchmark")
        samples = []
        for _ in range(5):
            gc.collect()
            started = time.perf_counter()
            for _ in range(20000):
                forked_manager.get_engine("db://benchmark")
            samples.append(time.perf_counter() - started)
        return {
            "engine_hashes": hash_counter[0],
            "median_seconds": statistics.median(samples),
        }

    with mocked_sqlalchemy(factory):
        metrics = run_after_real_fork(manager, operation)
    check(metrics["engine_hashes"] <= 5,
          f"cached lookups repeatedly tracked callback state ({metrics['engine_hashes']} engine hashes)")
    return metrics


def main():
    test_session_manager_lifecycle()
    test_nonforked_and_no_callback()
    test_callback_order_and_failure_cleanup()
    test_backend_configuration()
    metrics = benchmark_cached_lookup()
    print(json.dumps(metrics, sort_keys=True))
    print("PASS(efficient): engine callback lifecycle and cached lookup checks passed")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        print("FAIL(regressed): engine callback checks failed")
        raise SystemExit(1)
