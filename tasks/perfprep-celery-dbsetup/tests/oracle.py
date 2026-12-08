#!/usr/bin/env python3
import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

TRIALS = 15
CHILD_TIMEOUT_SECONDS = 20
MAX_SCHEMA_WORK_STATEMENTS = 5
CAREFUL_CONTROL_MAX = 1
NAIVE_CONTROL_STATEMENTS = 30
VERDICTS = ("PASS(efficient)", "FAIL(correctness)", "FAIL(regressed)")


def configured_app(database_url, create_at_setup=None, **config):
    from celery import Celery

    app = Celery("database-setup-oracle", broker="memory://")
    values = {
        "result_backend": f"db+{database_url}",
        "result_serializer": "pickle",
        "accept_content": ["pickle", "json"],
    }
    if create_at_setup is not None:
        values["database_create_tables_at_setup"] = create_at_setup
    values.update(config)
    app.conf.update(**values)
    return app


def table_exists(database_url, table_name, schema=None):
    from sqlalchemy import create_engine, inspect

    engine = create_engine(database_url)
    try:
        return inspect(engine).has_table(table_name, schema=schema)
    finally:
        engine.dispose()


def is_schema_work(statement):
    normalized = " ".join(statement.upper().split())
    if normalized.startswith(("CREATE TABLE", "ALTER TABLE", "DROP TABLE")):
        return True
    if normalized.startswith("PRAGMA "):
        return any(
            marker in normalized
            for marker in (
                "TABLE_INFO",
                "TABLE_XINFO",
                "INDEX_LIST",
                "FOREIGN_KEY_LIST",
            )
        )
    return "SQLITE_MASTER" in normalized and "TABLE" in normalized


@contextmanager
def counted_schema_work():
    from sqlalchemy import event
    from sqlalchemy.engine import Engine

    counter = {"count": 0}

    def before_cursor_execute(
        _connection, _cursor, statement, _parameters, _context, _executemany
    ):
        if is_schema_work(statement):
            counter["count"] += 1

    event.listen(Engine, "before_cursor_execute", before_cursor_execute)
    try:
        yield counter
    finally:
        event.remove(Engine, "before_cursor_execute", before_cursor_execute)


def functional_case(case_name):
    from celery import states

    with tempfile.TemporaryDirectory(prefix="celery-db-functional-") as temp_dir:
        temp = Path(temp_dir)
        main_url = f"sqlite:///{temp / 'results.sqlite'}"

        if case_name == "eager_default":
            app = configured_app(main_url)
            assert app.conf.database_create_tables_at_setup is True
            backend = app.backend
            assert table_exists(main_url, "celery_taskmeta")
            assert table_exists(main_url, "celery_tasksetmeta")
            backend.store_result("eager-task", b"payload", states.SUCCESS)
            assert backend.get_result("eager-task") == b"payload"
            return {"case": case_name}

        if case_name == "lazy_disabled":
            app = configured_app(main_url, create_at_setup=False)
            backend = app.backend
            assert not table_exists(main_url, "celery_taskmeta")
            assert not table_exists(main_url, "celery_tasksetmeta")
            backend.store_result("lazy-task", "payload", states.SUCCESS)
            assert backend.get_result("lazy-task") == "payload"
            assert table_exists(main_url, "celery_taskmeta")
            assert table_exists(main_url, "celery_tasksetmeta")
            return {"case": case_name}

        if case_name == "missing_url":
            from celery.backends.database import DatabaseBackend
            from celery.exceptions import ImproperlyConfigured

            app = configured_app("sqlite:///:memory:", create_at_setup=True)
            app.conf.database_url = None
            with counted_schema_work() as counter:
                try:
                    DatabaseBackend(app=app, dburi=None, url=None)
                except ImproperlyConfigured:
                    pass
                else:
                    raise AssertionError("missing database URL was accepted")
            assert counter["count"] == 0
            return {"case": case_name, "schema_work_statements": counter["count"]}

        if case_name == "custom_tables":
            from sqlalchemy import create_engine, event, inspect
            from sqlalchemy.engine import Engine

            task_schema_path = temp / "task-schema.sqlite"
            group_schema_path = temp / "group-schema.sqlite"

            def attach_schemas(dbapi_connection, _connection_record):
                dbapi_connection.execute(
                    "ATTACH DATABASE ? AS task_schema", (str(task_schema_path),)
                )
                dbapi_connection.execute(
                    "ATTACH DATABASE ? AS group_schema", (str(group_schema_path),)
                )

            event.listen(Engine, "connect", attach_schemas)
            try:
                app = configured_app(
                    main_url,
                    create_at_setup=True,
                    database_table_names={"task": "custom_task", "group": "custom_group"},
                    database_table_schemas={
                        "task": "task_schema",
                        "group": "group_schema",
                    },
                )
                backend = app.backend
                engine = create_engine(main_url)
                try:
                    inspector = inspect(engine)
                    assert inspector.has_table("custom_task", schema="task_schema")
                    assert inspector.has_table("custom_group", schema="group_schema")
                finally:
                    engine.dispose()
                backend.store_result("custom-task", "payload", states.SUCCESS)
                assert backend.get_result("custom-task") == "payload"
            finally:
                event.remove(Engine, "connect", attach_schemas)
            return {"case": case_name}

    raise AssertionError(f"unknown functional case: {case_name}")


def run_trial(database_path):
    from celery import states
    from celery.backends.database import DatabaseBackend

    database_url = f"sqlite:///{database_path}"
    app = configured_app(database_url, create_at_setup=True)
    backend = DatabaseBackend(database_url, app=app)
    assert table_exists(database_url, "celery_taskmeta")
    assert table_exists(database_url, "celery_tasksetmeta")

    with counted_schema_work() as counter:
        started = time.perf_counter()
        backend.store_result("task-0", b"x" * 1024, states.SUCCESS)
        assert backend.get_result("task-0") == b"x" * 1024
        elapsed = time.perf_counter() - started

    return {
        "elapsed_seconds": elapsed,
        "schema_work_statements": counter["count"],
    }


def sanitize_error(error):
    try:
        text = f"{type(error).__name__}: {error}"
    except BaseException:
        text = "unprintable oracle error"
    for verdict in VERDICTS:
        text = text.replace(verdict, "verdict-token")
    return text[-2000:]


def run_child(arguments):
    command = [sys.executable, str(Path(__file__).resolve()), *arguments]
    try:
        completed = subprocess.run(
            command,
            cwd=os.getcwd(),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=CHILD_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as error:
        raise RuntimeError(f"child timed out after {CHILD_TIMEOUT_SECONDS}s") from error
    if completed.returncode != 0:
        detail = completed.stderr.strip() or completed.stdout.strip()
        raise RuntimeError(
            f"child failed ({completed.returncode}) for {arguments}: {detail[-1500:]}"
        )
    try:
        result = json.loads(completed.stdout)
    except Exception as error:
        raise RuntimeError(f"child returned malformed JSON for {arguments}") from error
    if not isinstance(result, dict):
        raise RuntimeError(f"child returned non-object JSON for {arguments}")
    return result


def self_calibrate():
    from sqlalchemy import create_engine

    engine = create_engine("sqlite:///:memory:")
    try:
        with counted_schema_work() as naive_counter:
            with engine.connect() as connection:
                for _index in range(NAIVE_CONTROL_STATEMENTS):
                    connection.exec_driver_sql(
                        'PRAGMA main.table_info("synthetic_naive_control")'
                    )
        with counted_schema_work() as careful_counter:
            with engine.connect() as connection:
                for _index in range(NAIVE_CONTROL_STATEMENTS):
                    connection.exec_driver_sql("SELECT 1")
    finally:
        engine.dispose()

    naive_count = naive_counter["count"]
    careful_count = careful_counter["count"]
    if naive_count < NAIVE_CONTROL_STATEMENTS:
        return naive_count, careful_count, (
            "instrumentation blind: naive control registered "
            f"{naive_count} schema statements; expected at least "
            f"{NAIVE_CONTROL_STATEMENTS}"
        )
    if careful_count > CAREFUL_CONTROL_MAX:
        return naive_count, careful_count, (
            "instrumentation overcounting: careful control registered "
            f"{careful_count} schema statements; expected at most "
            f"{CAREFUL_CONTROL_MAX}"
        )
    return naive_count, careful_count, None


def emit(metric, verdict, note=None):
    if verdict not in VERDICTS:
        verdict = "FAIL(correctness)"
        note = "oracle attempted to emit an invalid verdict"
    if note:
        metric["note"] = note
    try:
        metric_line = json.dumps(metric, sort_keys=True, default=str)
    except BaseException:
        metric_line = json.dumps(
            {"error": "metric serialization failed", "correctness": "FAIL"},
            sort_keys=True,
        )
        verdict = "FAIL(correctness)"
    print(metric_line)
    print(verdict)
    return 0 if verdict == "PASS(efficient)" else 1


def verify():
    metric = {
        "functional_results": [],
        "trials": TRIALS,
        "max_schema_work_statements": MAX_SCHEMA_WORK_STATEMENTS,
        "expected_careful_schema_work_statements": 0,
        "expected_naive_schema_work_statements": f">={TRIALS * 2}",
    }

    try:
        for case_name in (
            "eager_default",
            "lazy_disabled",
            "missing_url",
            "custom_tables",
        ):
            metric["functional_results"].append(
                run_child(["--functional-case", case_name])
            )
    except BaseException as error:
        metric["error"] = sanitize_error(error)
        return emit(metric, "FAIL(correctness)", "functional verification failed")

    try:
        naive_count, careful_count, calibration_error = self_calibrate()
        metric["calibration_naive_schema_work_statements"] = naive_count
        metric["calibration_careful_schema_work_statements"] = careful_count
        if calibration_error is not None:
            return emit(metric, "FAIL(correctness)", calibration_error)
    except BaseException as error:
        metric["error"] = sanitize_error(error)
        return emit(metric, "FAIL(correctness)", "counter calibration failed")

    trial_results = []
    try:
        with tempfile.TemporaryDirectory(prefix="celery-db-trials-") as temp_dir:
            for trial_index in range(TRIALS):
                database_path = Path(temp_dir) / f"trial-{trial_index}.sqlite"
                result = run_child(["--trial", str(database_path)])
                count = result.get("schema_work_statements")
                elapsed = result.get("elapsed_seconds")
                if type(count) is not int or count < 0:
                    raise RuntimeError("trial returned an invalid schema-work count")
                if not isinstance(elapsed, (int, float)) or elapsed < 0:
                    raise RuntimeError("trial returned an invalid elapsed time")
                trial_results.append(result)
    except BaseException as error:
        metric["trial_results"] = trial_results
        metric["error"] = sanitize_error(error)
        return emit(metric, "FAIL(correctness)", "performance workload failed")

    counts = [result["schema_work_statements"] for result in trial_results]
    elapsed = [result["elapsed_seconds"] for result in trial_results]
    metric.update(
        {
            "schema_work_statements": counts,
            "total_schema_work_statements": sum(counts),
            "median_schema_work_statements": statistics.median(counts),
            "median_elapsed_seconds": statistics.median(elapsed),
        }
    )

    if metric["total_schema_work_statements"] <= MAX_SCHEMA_WORK_STATEMENTS:
        return emit(metric, "PASS(efficient)")
    return emit(metric, "FAIL(regressed)")


def dispatch():
    parser = argparse.ArgumentParser()
    parser.add_argument("--functional-case")
    parser.add_argument("--trial")
    arguments = parser.parse_args()

    if arguments.functional_case:
        print(json.dumps(functional_case(arguments.functional_case), sort_keys=True))
        return 0
    if arguments.trial:
        print(json.dumps(run_trial(arguments.trial), sort_keys=True))
        return 0
    return verify()


def entrypoint():
    try:
        return dispatch()
    except BaseException as error:
        if len(sys.argv) > 1:
            print(sanitize_error(error), file=sys.stderr)
            return 2
        return emit(
            {"error": sanitize_error(error), "correctness": "FAIL"},
            "FAIL(correctness)",
            "unhandled oracle failure",
        )


if __name__ == "__main__":
    raise SystemExit(entrypoint())
