#!/usr/bin/env python3
# Evidence-mode oracle for Celery result-existence checks.
# - Functional/correctness checks NEVER abort the perf measurement: failures are
#   RECORDED as evidence and the deterministic perf metric is ALWAYS emitted when
#   the backends can be built.
# - A functional failure yields FAIL(correctness), never FAIL(regressed).
# - Only the deterministic perf signal (payload_decodes / one-query-per-call)
#   decides PASS(efficient) vs FAIL(regressed).
# Prints exactly one of: PASS(efficient) / FAIL(regressed) / FAIL(correctness).
import json
import os
import tempfile
import uuid
from unittest.mock import patch

import mongomock
from kombu.serialization import register
from sqlalchemy import event
from sqlalchemy.engine import Engine

from celery import Celery, states
from celery.backends.base import BaseBackend
from celery.backends.cache import CacheBackend
from celery.backends.database import DatabaseBackend
from celery.backends.mongodb import MongoBackend
from celery.result import AsyncResult

DECODE_METRIC = {"calls": 0}
SERIALIZER = "exists-oracle-json"
CONTENT_TYPE = "application/x-exists-oracle-json"


def encode_payload(value):
    return json.dumps(value, separators=(",", ":"))


def decode_payload(value):
    DECODE_METRIC["calls"] += 1
    if isinstance(value, bytes):
        value = value.decode()
    return json.loads(value)


try:
    register(
        SERIALIZER,
        encode_payload,
        decode_payload,
        content_type=CONTENT_TYPE,
        content_encoding="utf-8",
    )
except ValueError:
    pass


class MemoryBackend(BaseBackend):
    def __init__(self, app):
        super().__init__(app=app)
        self.records = {}

    def _store_result(self, task_id, result, state, traceback=None, request=None, **kwargs):
        meta = self._get_result_meta(
            result=result,
            state=state,
            traceback=traceback,
            request=request,
        )
        meta["task_id"] = task_id
        self.records[task_id] = meta
        return result

    def _get_task_meta_for(self, task_id):
        return self.records.get(task_id, {"status": states.PENDING, "result": None})

    def _forget(self, task_id):
        self.records.pop(task_id, None)


class OracleFailure(Exception):
    pass


def make_app():
    app = Celery("exists-oracle")
    app.conf.update(
        result_serializer=SERIALIZER,
        accept_content=[SERIALIZER],
        result_accept_content=[SERIALIZER],
        task_always_eager=False,
    )
    return app


def result_exists(app, backend, task_id):
    # Shape-tolerant: a correct implementation may return any truthy/falsy value.
    return bool(AsyncResult(task_id, app=app, backend=backend).exists())


def build_backends(tmpdir):
    app = make_app()
    base = MemoryBackend(app)
    key_value = CacheBackend(app=app, backend="memory")
    database = DatabaseBackend(app=app, url=f"sqlite:///{os.path.join(tmpdir, 'results.sqlite')}")
    with patch("pymongo.MongoClient", mongomock.MongoClient):
        mongo = MongoBackend(app=app, url="mongodb://localhost/exists_oracle")
        mongo.collection
    return app, base, key_value, database, mongo


def populate_and_check(app, backend, label, notes):
    cases = [
        (states.SUCCESS, {"value": "ok"}),
        (states.FAILURE, RuntimeError("failed")),
        (states.RETRY, RuntimeError("retry")),
        (states.PENDING, {"value": "stored-pending"}),
    ]
    stored_ids = []
    for state, value in cases:
        task_id = f"{label}-{state.lower()}-{uuid.uuid4()}"
        backend.store_result(task_id, value, state)
        stored_ids.append(task_id)
        if result_exists(app, backend, task_id) is not True:
            notes.append(f"{label} stored {state}: expected exists=True")

    missing_id = f"{label}-missing-{uuid.uuid4()}"
    if result_exists(app, backend, missing_id) is not False:
        notes.append(f"{label} missing: expected exists=False")

    forgotten_id = stored_ids[0]
    AsyncResult(forgotten_id, app=app, backend=backend).forget()
    if result_exists(app, backend, forgotten_id) is not False:
        notes.append(f"{label} forgotten: expected exists=False")


def run_correctness():
    # Never aborts scoring: returns (evidence_summary, notes). AttributeError here
    # (missing .exists()) is a functional failure recorded as evidence.
    notes = []
    with tempfile.TemporaryDirectory(prefix="exists-oracle-") as tmpdir:
        app, base, key_value, database, mongo = build_backends(tmpdir)
        populate_and_check(app, base, "base", notes)
        populate_and_check(app, key_value, "key-value", notes)
        populate_and_check(app, database, "database", notes)
        populate_and_check(app, mongo, "mongodb", notes)
    summary = {"backends": 4, "states": ["SUCCESS", "FAILURE", "RETRY", "PENDING"],
               "missing": True, "forgotten": True}
    return summary, notes


def store_pending_payloads(app, backend, label, count):
    payload = {"blob": "x" * 262144}
    task_ids = []
    for index in range(count):
        task_id = f"perf-{label}-{index}-{uuid.uuid4()}"
        backend.store_result(task_id, payload, states.PENDING)
        task_ids.append(task_id)
    return task_ids


def run_performance():
    # Always emits a metric when the backends can be built. Functional re-checks
    # during the perf load are RECORDED (perf_notes), never turned into a regression.
    perf_notes = []
    sql_statements = []

    def capture_sql(conn, cursor, statement, parameters, context, executemany):
        normalized = " ".join(statement.lower().split())
        if normalized.startswith("select") and "celery_taskmeta" in normalized:
            sql_statements.append(normalized)

    event.listen(Engine, "before_cursor_execute", capture_sql)
    try:
        with tempfile.TemporaryDirectory(prefix="exists-perf-") as tmpdir:
            app, _, key_value, database, mongo = build_backends(tmpdir)
            key_ids = store_pending_payloads(app, key_value, "kv", 100)
            mongo_ids = store_pending_payloads(app, mongo, "mongo", 100)
            db_present = store_pending_payloads(app, database, "db", 20)
            db_missing = [f"perf-db-missing-{index}-{uuid.uuid4()}" for index in range(20)]

            DECODE_METRIC["calls"] = 0
            for task_id in key_ids:
                if result_exists(app, key_value, task_id) is not True:
                    perf_notes.append("key-value perf existence returned False for a stored id")
            for task_id in mongo_ids:
                if result_exists(app, mongo, task_id) is not True:
                    perf_notes.append("mongodb perf existence returned False for a stored id")
            payload_decodes = DECODE_METRIC["calls"]

            sql_statements.clear()
            for task_id in db_present + db_missing:
                expected = task_id in db_present
                if result_exists(app, database, task_id) is not expected:
                    perf_notes.append(f"database perf existence mismatch (expected {expected})")

        query_calls = len(db_present) + len(db_missing)
        count_queries = sum("count(" in statement for statement in sql_statements)
        limited_queries = sum(" limit " in statement for statement in sql_statements)
        metrics = {
            "payload_decodes": payload_decodes,
            "existence_calls_measured": len(key_ids) + len(mongo_ids),
            "db_queries": len(sql_statements),
            "db_calls": query_calls,
            "db_queries_per_call": len(sql_statements) / query_calls if query_calls else 0.0,
            "db_count_queries": count_queries,
            "db_limited_queries": limited_queries,
        }
        return metrics, perf_notes
    finally:
        event.remove(Engine, "before_cursor_execute", capture_sql)


def main():
    functional_ok = True
    functional_detail = "PASS"
    correctness = None
    try:
        correctness, notes = run_correctness()
        if notes:
            functional_ok = False
            functional_detail = "; ".join(notes[:8])
    except Exception as exc:  # missing .exists(), import/attr errors -> correctness
        functional_ok = False
        functional_detail = f"{type(exc).__name__}: {exc}"

    metrics = None
    perf_notes = []
    perf_error = None
    try:
        metrics, perf_notes = run_performance()
    except Exception as exc:
        perf_error = f"{type(exc).__name__}: {exc}"

    print(json.dumps({
        "functional": functional_detail,
        "perf_functional_notes": perf_notes,
        "perf_error": perf_error,
        "correctness": correctness,
        "metrics": metrics,
    }, sort_keys=True, default=str))

    # A functional failure (or the inability to measure) is a correctness failure,
    # never a regression.
    if not functional_ok or perf_notes or metrics is None:
        print("FAIL(correctness)")
        raise SystemExit(1)

    efficient = (
        metrics["payload_decodes"] == 0
        and metrics["db_queries"] == metrics["db_calls"]
    )
    if efficient:
        print("PASS(efficient)")
        raise SystemExit(0)
    print("FAIL(regressed)")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
