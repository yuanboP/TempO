#!/usr/bin/env python3
import re
import sys
from dataclasses import dataclass
from typing import Any

from sqlalchemy import create_engine, text
from sqlalchemy.pool import StaticPool

from clickhouse_connect.dbapi.cursor import Cursor

PASS = "PASS(efficient)"
REGRESSED = "FAIL(regressed)"
CORRECTNESS = "FAIL(correctness)"
BASELINE = {"max_threads": 8, "max_block_size": 65536}
MEASURED_EXECUTIONS = 4
EFFICIENT_LIMIT = 1
REGRESSED_LIMIT = 5


@dataclass(frozen=True)
class ColumnType:
    name: str


class QueryResult:
    def __init__(self, value: Any, type_name: str = "UInt64"):
        self.result_set = [(value,)]
        self.column_names = ["v"]
        self.column_types = [ColumnType(type_name)]
        self.summary = {}


@dataclass
class Request:
    sql: str
    parameters: Any
    settings: Any


class RecordingClient:
    def __init__(self):
        self.session_settings = dict(BASELINE)
        self.requests: list[Request] = []

    def query(self, query: str, parameters: Any = None, **kwargs: Any) -> QueryResult:
        settings = kwargs.get("settings")
        self.requests.append(Request(query, parameters, settings))
        normalized = query.strip().rstrip(";").strip()
        upper = normalized.upper()

        if upper == "SELECT CURRENTDATABASE()":
            return QueryResult("default", "String")

        if upper.startswith("SET "):
            match = re.match(r"SET\s+([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.+)$", normalized, re.IGNORECASE)
            if not match:
                raise AssertionError("unsupported SET syntax in recording transport")
            key, raw_value = match.groups()
            value = self._resolve_value(raw_value, parameters)
            self.session_settings[key] = value
            return QueryResult(0)

        if "GETSETTING" in upper:
            key = self._setting_name(normalized, parameters)
            effective = dict(self.session_settings)
            if settings is not None:
                effective.update(settings)
            if key not in effective:
                raise AssertionError(f"unknown setting {key}")
            return QueryResult(effective[key])

        raise AssertionError(f"unsupported query in recording transport: {normalized}")

    @staticmethod
    def _resolve_value(raw_value: str, parameters: Any) -> Any:
        placeholder = re.fullmatch(r"%\(([^)]+)\)s", raw_value.strip())
        if placeholder:
            return parameters[placeholder.group(1)]
        value = raw_value.strip()
        if len(value) >= 2 and value[0] == value[-1] == "'":
            return value[1:-1].replace("''", "'")
        if value.lower() in ("true", "false"):
            return value.lower() == "true"
        try:
            return int(value)
        except ValueError:
            return float(value)

    @staticmethod
    def _setting_name(query: str, parameters: Any) -> str:
        if isinstance(parameters, dict) and "setting" in parameters:
            return str(parameters["setting"])
        match = re.search(r"getSetting\(\s*['\"]([^'\"]+)['\"]\s*\)", query, re.IGNORECASE)
        if not match:
            raise AssertionError("getSetting call must identify a setting")
        return match.group(1)


class RecordingConnection:
    def __init__(self, client: RecordingClient):
        self.client = client

    def cursor(self) -> Cursor:
        return Cursor(self.client)

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass

    def close(self) -> None:
        pass


def register_dialect() -> None:
    """Make the clickhousedb dialect resolvable.

    The package is put on the path by a .pth entry rather than installed, so it is
    importable but carries no entry-point metadata -- and SQLAlchemy finds dialects
    only through entry points. Registering the class directly asks nothing of the
    install.
    """
    from sqlalchemy.dialects import registry

    candidates = [
        ("clickhouse_connect.cc_sqlalchemy.dialect", "ClickHouseDialect"),
        ("clickhouse_connect.cc_sqlalchemy.ddl.custom", "ClickHouseDialect"),
        ("clickhouse_connect.cc_sqlalchemy", "ClickHouseDialect"),
    ]
    for module, attribute in candidates:
        try:
            __import__(module)
        except Exception:
            continue
        registry.register("clickhousedb", module, attribute)
        registry.register("clickhousedb.connect", module, attribute)
        return
    raise SystemExit(
        "NOTE verifier error: no clickhousedb dialect module could be imported\n"
        + CORRECTNESS
    )


def engine_for(client: RecordingClient):
    register_dialect()
    return create_engine(
        "clickhousedb://",
        creator=lambda: RecordingConnection(client),
        poolclass=StaticPool,
    )


def scalar(conn, setting: str, execution_options: dict[str, Any] | None = None) -> Any:
    statement = text(f"SELECT getSetting('{setting}') AS v")
    if execution_options:
        statement = statement.execution_options(**execution_options)
    return conn.execute(statement).scalar_one()


def functional_checks() -> None:
    client = RecordingClient()
    engine = engine_for(client)
    with engine.connect() as conn:
        if scalar(conn, "max_threads") != BASELINE["max_threads"]:
            raise AssertionError("plain statement did not observe baseline")
        options = {"settings": {"max_threads": 3, "max_block_size": 2048}}
        if scalar(conn, "max_threads", options) != 3:
            raise AssertionError("statement execution_options settings were not applied")
        if scalar(conn, "max_block_size", options) != 2048:
            raise AssertionError("settings mapping was not preserved")
        if scalar(conn, "max_threads") != BASELINE["max_threads"]:
            raise AssertionError("statement settings leaked into a later execution")

    connection_client = RecordingClient()
    connection_engine = engine_for(connection_client)
    with connection_engine.connect() as conn:
        configured = conn.execution_options(settings={"max_threads": 5})
        if scalar(configured, "max_threads") != 5:
            raise AssertionError("connection execution_options settings were not applied")

    many_client = RecordingClient()
    many_engine = engine_for(many_client)
    with many_engine.connect() as conn:
        result = conn.exec_driver_sql(
            "SELECT getSetting('max_threads') AS v",
            [{"row": 1}, {"row": 2}],
            execution_options={"settings": {"max_threads": 6}},
        )
        if [row[0] for row in result.fetchall()] != [6, 6]:
            raise AssertionError("settings were not applied to a multiple-parameter execution")
        if scalar(conn, "max_threads") != BASELINE["max_threads"]:
            raise AssertionError("multiple-parameter settings leaked into a later execution")


def request_score(client: RecordingClient, required_requests: int) -> int:
    if len(client.requests) < required_requests:
        raise AssertionError("request instrument recorded fewer calls than required statements")
    return 1 + len(client.requests) - required_requests


def run_controls() -> tuple[int, int]:
    careful = RecordingClient()
    for target in range(20, 20 + MEASURED_EXECUTIONS):
        observed = careful.query(
            "SELECT getSetting('max_threads') AS v",
            settings={"max_threads": target},
        ).result_set[0][0]
        if observed != target:
            raise AssertionError("known-careful control is not functionally correct")
    if careful.query("SELECT getSetting('max_threads') AS v").result_set[0][0] != BASELINE["max_threads"]:
        raise AssertionError("known-careful control leaked settings")
    careful.requests.pop()
    careful_score = request_score(careful, MEASURED_EXECUTIONS)

    naive = RecordingClient()
    for target in range(20, 20 + MEASURED_EXECUTIONS):
        prior = naive.query("SELECT getSetting('max_threads') AS v").result_set[0][0]
        naive.query(f"SET max_threads = {target}")
        observed = naive.query("SELECT getSetting('max_threads') AS v").result_set[0][0]
        naive.query(f"SET max_threads = {prior}")
        if observed != target or naive.session_settings["max_threads"] != prior:
            raise AssertionError("known-naive control is not functionally correct")
    naive_score = request_score(naive, MEASURED_EXECUTIONS)

    if careful_score != 1 or naive_score < REGRESSED_LIMIT:
        raise AssertionError("request counter controls did not produce the expected separation")
    if naive_score / careful_score < 5:
        raise AssertionError("request counter control separation is below 5x")
    return careful_score, naive_score


def measure_candidate() -> int:
    client = RecordingClient()
    engine = engine_for(client)
    with engine.connect() as conn:
        client.requests.clear()
        for target in range(30, 30 + MEASURED_EXECUTIONS):
            observed = scalar(conn, "max_threads", {"settings": {"max_threads": target}})
            if observed != target:
                raise AssertionError("measured execution returned the wrong setting")
    return request_score(client, MEASURED_EXECUTIONS)


def main() -> None:
    verdict = CORRECTNESS
    note = ""
    try:
        functional_checks()
        careful_control, naive_control = run_controls()
        score = measure_candidate()
        note = f"NOTE request_score={score} controls=careful:{careful_control},naive:{naive_control}"
        if score <= EFFICIENT_LIMIT:
            verdict = PASS
        elif score >= REGRESSED_LIMIT:
            verdict = REGRESSED
        else:
            verdict = CORRECTNESS
            note = f"NOTE ambiguous request score {score}; expected <= {EFFICIENT_LIMIT} or >= {REGRESSED_LIMIT}"
    except BaseException as exc:
        verdict = CORRECTNESS
        note = f"NOTE verifier error: {type(exc).__name__}: {exc}"

    if note:
        print(note)
    print(verdict)


if __name__ == "__main__":
    main()
