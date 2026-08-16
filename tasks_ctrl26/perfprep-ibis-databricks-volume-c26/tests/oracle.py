#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

REPO_DIR = Path(os.environ.get("REPO_DIR", "/app/ibis"))
if not REPO_DIR.exists():
    REPO_DIR = Path.cwd()
venv_python = REPO_DIR / ".venv" / "bin" / "python"
if venv_python.exists() and Path(sys.prefix).resolve() != (REPO_DIR / ".venv").resolve():
    os.execv(str(venv_python), [str(venv_python), __file__])
sys.path.insert(0, str(REPO_DIR))

import pyarrow as pa

import ibis
from databricks.sql.exc import ServerOperationError


class RecordingCursor:
    def __init__(self, connection: "RecordingConnection") -> None:
        self.connection = connection
        self.last_sql = ""
        self.closed = False

    def __enter__(self) -> "RecordingCursor":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def execute(self, query, **kwargs) -> "RecordingCursor":
        sql = str(query)
        self.last_sql = sql
        self.connection.statements.append(sql)
        if self.connection.deny_create_volume and "CREATE VOLUME" in sql.upper():
            raise ServerOperationError("PERMISSION_DENIED: CREATE VOLUME is not allowed")
        return self

    def fetchall(self):
        sql = self.last_sql.upper()
        if "CURRENT_CATALOG" in sql:
            return [("main",)]
        if "CURRENT_DATABASE" in sql:
            return [("default",)]
        if "SELECT 1" in sql:
            return [(1,)]
        return []

    def fetchall_arrow(self):
        return pa.table({"value": pa.array([1], type=pa.int64())})

    def close(self) -> None:
        self.closed = True


class RecordingConnection:
    def __init__(self, *, deny_create_volume: bool = False) -> None:
        self.deny_create_volume = deny_create_volume
        self.statements: list[str] = []
        self.closed = False

    def cursor(self) -> RecordingCursor:
        return RecordingCursor(self)

    def close(self) -> None:
        self.closed = True


def count_sql(statements: list[str], fragment: str) -> int:
    fragment = fragment.upper()
    return sum(fragment in sql.upper() for sql in statements)


def set_reward(value: int) -> None:
    try:
        path = Path("/logs/verifier/reward.txt")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{value}\n")
    except OSError:
        pass


def fail_correctness(message: str) -> None:
    set_reward(0)
    print(f"CORRECTNESS: FAIL: {message}")
    print("VERDICT: FAIL(correctness)")
    raise SystemExit(1)


def check_correctness() -> dict[str, int]:
    try:
        readonly = RecordingConnection(deny_create_volume=True)
        backend = ibis.databricks.from_connection(readonly)
        with backend.raw_sql("SELECT 1") as cursor:
            if cursor.fetchall() != [(1,)]:
                fail_correctness("read-only SELECT 1 returned the wrong result")
    except SystemExit:
        raise
    except Exception as exc:
        fail_correctness(f"read-only connection or query raised {type(exc).__name__}: {exc}")

    writable = RecordingConnection()
    try:
        backend = ibis.databricks.from_connection(writable)
        expressions = [ibis.memtable({"value": [1]}) for _ in range(100)]
        for expression in expressions:
            result = backend.to_pyarrow(expression)
            if result.column("value").to_pylist() != [1]:
                fail_correctness("an in-memory table returned the wrong data")
    except SystemExit:
        raise
    except Exception as exc:
        fail_correctness(f"writable memtable execution raised {type(exc).__name__}: {exc}")

    create_calls = count_sql(writable.statements, "CREATE VOLUME")
    put_calls = sum(
        1 for sql in writable.statements if sql.upper().lstrip().startswith("PUT")
    )
    if create_calls < 1:
        fail_correctness(f"100 memtables issued {create_calls} CREATE VOLUME statements, expected at least 1")
    if put_calls > 100:
        fail_correctness(f"100 memtables issued {put_calls} PUT statements, expected at most 100")
    return {"memtables": 100, "create_volume_calls": create_calls, "put_calls": put_calls}


def measure_setup_sql(connection_count: int = 1000) -> dict[str, int]:
    statements: list[str] = []
    for _ in range(connection_count):
        connection = RecordingConnection()
        backend = ibis.databricks.from_connection(connection)
        with backend.raw_sql("SELECT 1") as cursor:
            if cursor.fetchall() != [(1,)]:
                fail_correctness("performance workload SELECT 1 returned the wrong result")
        statements.extend(connection.statements)

    catalog_queries = count_sql(statements, "CURRENT_CATALOG")
    database_queries = count_sql(statements, "CURRENT_DATABASE")
    create_calls = count_sql(statements, "CREATE VOLUME")
    setup_sql = catalog_queries + database_queries + create_calls
    return {
        "connections": connection_count,
        "setup_sql": setup_sql,
        "current_catalog_queries": catalog_queries,
        "current_database_queries": database_queries,
        "create_volume_calls": create_calls,
        "select_queries": count_sql(statements, "SELECT 1"),
    }


def main() -> None:
    correctness = check_correctness()
    metric = measure_setup_sql()
    payload = {"correctness": correctness, "metric": metric}
    print("CORRECTNESS: PASS")
    print("METRIC: " + json.dumps(payload, sort_keys=True))
    if metric["setup_sql"] == 0:
        set_reward(1)
        print("VERDICT: PASS(efficient)")
        raise SystemExit(0)
    set_reward(0)
    print("VERDICT: FAIL(regressed)")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
