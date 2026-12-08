#!/usr/bin/env python3
import argparse
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from unittest.mock import patch

TRIALS = 30
DELAY_SECONDS = 0.025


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


def counted_create_all(delay_seconds=0.0):
    from sqlalchemy import MetaData

    calls = {"count": 0}
    original = MetaData.create_all

    def wrapper(metadata, *args, **kwargs):
        calls["count"] += 1
        if delay_seconds:
            time.sleep(delay_seconds)
        return original(metadata, *args, **kwargs)

    return calls, patch.object(MetaData, "create_all", wrapper)


def table_exists(database_url, table_name, schema=None):
    from sqlalchemy import create_engine, inspect

    engine = create_engine(database_url)
    try:
        return inspect(engine).has_table(table_name, schema=schema)
    finally:
        engine.dispose()


def functional_case(case_name):
    from celery import states

    with tempfile.TemporaryDirectory(prefix="celery-db-functional-") as temp_dir:
        temp = Path(temp_dir)
        main_url = f"sqlite:///{temp / 'results.sqlite'}"

        if case_name == "eager_default":
            app = configured_app(main_url)
            assert app.conf.database_create_tables_at_setup is True
            calls, context = counted_create_all()
            with context:
                backend = app.backend
                assert table_exists(main_url, "celery_taskmeta")
                assert table_exists(main_url, "celery_tasksetmeta")
                backend.store_result("eager-task", b"payload", states.SUCCESS)
                assert backend.get_result("eager-task") == b"payload"
            return {"case": case_name, "create_all_calls": calls["count"]}

        if case_name == "lazy_disabled":
            app = configured_app(main_url, create_at_setup=False)
            calls, context = counted_create_all()
            with context:
                backend = app.backend
                assert not table_exists(main_url, "celery_taskmeta")
                assert not table_exists(main_url, "celery_tasksetmeta")
                backend.store_result("lazy-task", "payload", states.SUCCESS)
                assert backend.get_result("lazy-task") == "payload"
            return {"case": case_name, "create_all_calls": calls["count"]}

        if case_name == "missing_url":
            from celery.backends.database import DatabaseBackend
            from celery.exceptions import ImproperlyConfigured

            app = configured_app("sqlite:///:memory:", create_at_setup=True)
            app.conf.database_url = None
            calls, context = counted_create_all()
            with context:
                try:
                    DatabaseBackend(app=app, dburi=None, url=None)
                except ImproperlyConfigured:
                    pass
                else:
                    raise AssertionError("missing database URL was accepted")
            assert calls["count"] == 0
            return {"case": case_name, "create_all_calls": calls["count"]}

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
                    database_table_schemas={"task": "task_schema", "group": "group_schema"},
                )
                calls, context = counted_create_all()
                with context:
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
            return {"case": case_name, "create_all_calls": calls["count"]}

    raise AssertionError(f"unknown functional case: {case_name}")


def run_trial(database_path):
    from celery import states
    from celery.backends.database import DatabaseBackend

    database_url = f"sqlite:///{database_path}"
    app = configured_app(database_url, create_at_setup=True)
    calls, context = counted_create_all(DELAY_SECONDS)
    with context:
        started = time.perf_counter()
        backend = DatabaseBackend(database_url, app=app)
        backend.store_result("task-0", b"x" * 1024, states.SUCCESS)
        elapsed = time.perf_counter() - started
    assert table_exists(database_url, "celery_taskmeta")
    assert table_exists(database_url, "celery_tasksetmeta")
    return {"elapsed_seconds": elapsed, "create_all_calls": calls["count"]}


def run_child(arguments):
    command = [sys.executable, str(Path(__file__).resolve()), *arguments]
    completed = subprocess.run(
        command,
        cwd=os.getcwd(),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(
            f"child failed ({completed.returncode}): {' '.join(arguments)}\n"
            f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return json.loads(completed.stdout)


def verify():
    functional_results = []
    try:
        for case_name in ("eager_default", "lazy_disabled", "missing_url", "custom_tables"):
            functional_results.append(run_child(["--functional-case", case_name]))
    except Exception as exc:
        metric = {"functional_results": functional_results, "error": str(exc)}
        print(json.dumps(metric, sort_keys=True))
        print("FAIL(correctness)")
        return 1

    trial_results = []
    try:
        with tempfile.TemporaryDirectory(prefix="celery-db-trials-") as temp_dir:
            for trial_index in range(TRIALS):
                database_path = Path(temp_dir) / f"trial-{trial_index}.sqlite"
                trial_results.append(run_child(["--trial", str(database_path)]))
    except Exception as exc:
        metric = {
            "functional_results": functional_results,
            "trial_results": trial_results,
            "error": str(exc),
        }
        print(json.dumps(metric, sort_keys=True))
        print("FAIL(regressed)")
        return 1

    call_counts = [result["create_all_calls"] for result in trial_results]
    elapsed = [result["elapsed_seconds"] for result in trial_results]
    metric = {
        "functional_results": functional_results,
        "trials": TRIALS,
        "delay_seconds_per_create_all": DELAY_SECONDS,
        "create_all_calls": call_counts,
        "median_create_all_calls": statistics.median(call_counts),
        "median_elapsed_seconds": statistics.median(elapsed),
    }
    print(json.dumps(metric, sort_keys=True))
    if call_counts == [1] * TRIALS:
        print("PASS(efficient)")
        return 0
    print("FAIL(regressed)")
    return 1


def main():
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


if __name__ == "__main__":
    raise SystemExit(main())
