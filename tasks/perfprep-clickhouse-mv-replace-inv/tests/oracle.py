#!/usr/bin/env python3
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tempfile
import time


class OracleError(RuntimeError):
    pass


def find_repo() -> Path:
    candidates = []
    if os.environ.get("CLICKHOUSE_REPO"):
        candidates.append(Path(os.environ["CLICKHOUSE_REPO"]))
    candidates.extend([Path("/workspace/ClickHouse"), Path("/app/ClickHouse"), Path.cwd() / "ClickHouse", Path.cwd()])
    for candidate in candidates:
        if (candidate / "src/Interpreters/InterpreterCreateQuery.cpp").is_file():
            return candidate
    raise OracleError("ClickHouse source tree not found")


def build_binary(repo: Path | None) -> Path:
    override = os.environ.get("CLICKHOUSE_BINARY")
    if override:
        binary = Path(override)
        if binary.is_file():
            return binary
        raise OracleError(f"CLICKHOUSE_BINARY does not exist: {binary}")

    if repo is None:
        raise OracleError("ClickHouse source tree not found")

    binary = repo / "build/programs/clickhouse"
    jobs = os.environ.get("BUILD_JOBS", str(max(1, os.cpu_count() or 1)))
    command = ["cmake", "--build", str(repo / "build"), "--target", "clickhouse", "--parallel", jobs]
    completed = subprocess.run(command, cwd=repo, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if completed.returncode != 0:
        tail = "\n".join(completed.stdout.splitlines()[-80:])
        raise OracleError(f"build failed\n{tail}")
    if not binary.is_file():
        raise OracleError("build completed without build/programs/clickhouse")
    return binary


def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class ClickHouse:
    def __init__(self, binary: Path):
        self.binary = binary
        self.tempdir = Path(tempfile.mkdtemp(prefix="clickhouse-mv-oracle-"))
        self.port = free_port()
        self.process = None

    def start(self) -> None:
        data = self.tempdir / "data"
        logs = self.tempdir / "logs"
        data.mkdir()
        logs.mkdir()
        command = [
            str(self.binary), "server", "--",
            f"--path={data}",
            f"--logger.log={logs / 'server.log'}",
            f"--logger.errorlog={logs / 'error.log'}",
            "--listen_host=127.0.0.1",
            f"--tcp_port={self.port}",
            f"--http_port={free_port()}",
        ]
        self.process = subprocess.Popen(command, cwd=self.tempdir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        deadline = time.monotonic() + 90
        last_error = ""
        while time.monotonic() < deadline:
            try:
                self.query("SELECT 1")
                return
            except OracleError as error:
                last_error = str(error)
                if self.process.poll() is not None:
                    break
                time.sleep(0.5)
        log = logs / "error.log"
        detail = log.read_text(errors="replace")[-8000:] if log.exists() else last_error
        raise OracleError(f"server did not start\n{detail}")

    def query(self, sql: str, expect_success: bool = True) -> subprocess.CompletedProcess[str]:
        command = [
            str(self.binary), "client", "--host", "127.0.0.1", "--port", str(self.port),
            "--multiquery", "--format", "TabSeparatedRaw", "--query", sql,
        ]
        completed = subprocess.run(command, cwd=self.tempdir, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        if expect_success and completed.returncode != 0:
            raise OracleError(f"query failed ({completed.returncode}): {sql}\n{completed.stderr[-4000:]}")
        if not expect_success and completed.returncode == 0:
            raise OracleError(f"query unexpectedly succeeded: {sql}")
        return completed

    def close(self) -> None:
        if self.process is not None and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=5)
        shutil.rmtree(self.tempdir, ignore_errors=True)


def scalar(server: ClickHouse, sql: str) -> str:
    return server.query(sql).stdout.strip()


def check_functionality(server: ClickHouse) -> dict:
    server.query("""
        DROP DATABASE IF EXISTS fn_inner SYNC;
        CREATE DATABASE fn_inner ENGINE=Atomic;
        CREATE TABLE fn_inner.src (x UInt32) ENGINE=MergeTree ORDER BY x;
        CREATE OR REPLACE MATERIALIZED VIEW fn_inner.mv ENGINE=MergeTree ORDER BY x AS SELECT x FROM fn_inner.src;
        CREATE OR REPLACE MATERIALIZED VIEW fn_inner.mv ENGINE=MergeTree ORDER BY x AS SELECT x, x * 2 AS y FROM fn_inner.src;
        INSERT INTO fn_inner.src VALUES (2);

        DROP DATABASE IF EXISTS fn_to SYNC;
        CREATE DATABASE fn_to ENGINE=Atomic;
        CREATE TABLE fn_to.src (x UInt32) ENGINE=MergeTree ORDER BY x;
        CREATE TABLE fn_to.dst (x UInt32, y UInt32) ENGINE=MergeTree ORDER BY x;
        CREATE OR REPLACE MATERIALIZED VIEW fn_to.mv TO fn_to.dst AS SELECT x, x + 1 AS y FROM fn_to.src;
        INSERT INTO fn_to.src VALUES (5);
        CREATE OR REPLACE MATERIALIZED VIEW fn_to.mv TO fn_to.dst AS SELECT x, x + 2 AS y FROM fn_to.src;
        INSERT INTO fn_to.src VALUES (6);

        DROP DATABASE IF EXISTS fn_populate SYNC;
        CREATE DATABASE fn_populate ENGINE=Atomic;
        CREATE TABLE fn_populate.src (x UInt32) ENGINE=MergeTree ORDER BY x;
        INSERT INTO fn_populate.src VALUES (3), (4);
        CREATE OR REPLACE MATERIALIZED VIEW fn_populate.mv ENGINE=MergeTree ORDER BY x AS SELECT x FROM fn_populate.src;
        CREATE OR REPLACE MATERIALIZED VIEW fn_populate.mv ENGINE=MergeTree ORDER BY x POPULATE AS SELECT x * 2 AS x FROM fn_populate.src;

        DROP DATABASE IF EXISTS fn_refresh SYNC;
        CREATE DATABASE fn_refresh ENGINE=Atomic;
        CREATE TABLE fn_refresh.src (x UInt32) ENGINE=MergeTree ORDER BY x;
        CREATE OR REPLACE MATERIALIZED VIEW fn_refresh.mv REFRESH EVERY 1 HOUR ENGINE=MergeTree ORDER BY x AS SELECT x FROM fn_refresh.src;
        CREATE OR REPLACE MATERIALIZED VIEW fn_refresh.mv REFRESH EVERY 2 HOUR ENGINE=MergeTree ORDER BY x AS SELECT x FROM fn_refresh.src;
    """)

    checks = {
        "inner": scalar(server, "SELECT x, y FROM fn_inner.mv ORDER BY x") == "2\t4",
        "to_table": scalar(server, "SELECT x, y FROM fn_to.dst ORDER BY x") == "5\t6\n6\t8",
        "populate": scalar(server, "SELECT count(), sum(x) FROM fn_populate.mv") == "2\t14",
        "refreshable": "REFRESH EVERY 2 HOUR" in scalar(server, "SHOW CREATE TABLE fn_refresh.mv"),
    }
    if not all(checks.values()):
        raise OracleError(f"functional checks failed: {json.dumps(checks, sort_keys=True)}")

    server.query("DROP DATABASE fn_inner SYNC; DROP DATABASE fn_to SYNC; DROP DATABASE fn_populate SYNC; DROP DATABASE fn_refresh SYNC;")
    return checks


def catalog_metrics(server: ClickHouse) -> tuple[int, int, int]:
    row = scalar(server, """
        SELECT
            countIf(name = 'mv'),
            countIf(name = 'src'),
            count() - countIf(name IN ('mv', 'src'))
        FROM system.tables
        WHERE database = 'invariant'
    """)
    target, source, auxiliary = (int(value) for value in row.split("\t"))
    return target, source, auxiliary


def check_invariant(server: ClickHouse) -> tuple[bool, dict]:
    server.query("""
        DROP DATABASE IF EXISTS invariant SYNC;
        CREATE DATABASE invariant ENGINE=Atomic;
        CREATE TABLE invariant.src (x UInt32) ENGINE=MergeTree ORDER BY x;
        CREATE MATERIALIZED VIEW invariant.mv ENGINE=MergeTree ORDER BY x AS SELECT x, x * 2 AS y FROM invariant.src;
        INSERT INTO invariant.src VALUES (7), (13);
    """)
    original_definition = scalar(server, "SHOW CREATE TABLE invariant.mv")

    failed = server.query("""
        CREATE OR REPLACE MATERIALIZED VIEW invariant.mv
        ENGINE=MergeTree ORDER BY x POPULATE
        AS SELECT if(x = 13, throwIf(1), x) AS x, x * 3 AS y FROM invariant.src
    """, expect_success=False)

    target_failed, source_failed, auxiliary_failed = catalog_metrics(server)
    definition_preserved = scalar(server, "SHOW CREATE TABLE invariant.mv") == original_definition if target_failed == 1 else False

    pipeline_preserved = False
    if target_failed == 1:
        try:
            server.query("INSERT INTO invariant.src VALUES (17)")
            pipeline_preserved = scalar(server, "SELECT count() FROM invariant.mv WHERE x = 17 AND y = 34") == "1"
        except OracleError:
            pipeline_preserved = False

    success_query_ok = True
    try:
        server.query("""
            CREATE OR REPLACE MATERIALIZED VIEW invariant.mv
            ENGINE=MergeTree ORDER BY x
            AS SELECT x, x * 4 AS y FROM invariant.src;
            INSERT INTO invariant.src VALUES (19);
        """)
    except OracleError:
        success_query_ok = False

    if success_query_ok:
        target_success, source_success, auxiliary_success = catalog_metrics(server)
        success_pipeline = scalar(server, "SELECT count() FROM invariant.mv WHERE x = 19 AND y = 76") == "1"
    else:
        target_success = source_success = auxiliary_success = -1
        success_pipeline = False

    metrics = {
        "failed_replace_returncode": failed.returncode,
        "target_after_failure": target_failed,
        "source_after_failure": source_failed,
        "auxiliary_after_failure": auxiliary_failed,
        "definition_preserved": int(definition_preserved),
        "pipeline_preserved": int(pipeline_preserved),
        "target_after_success": target_success,
        "source_after_success": source_success,
        "auxiliary_after_success": auxiliary_success,
        "success_pipeline": int(success_pipeline),
    }
    preserved = all([
        target_failed == 1,
        source_failed == 1,
        auxiliary_failed == 1,
        definition_preserved,
        pipeline_preserved,
        target_success == 1,
        source_success == 1,
        auxiliary_success == 1,
        success_pipeline,
    ])
    return preserved, metrics


def emit(verdict: str, reward: int, payload: dict) -> None:
    logs = Path(os.environ.get("VERIFIER_LOG_DIR", "/logs/verifier"))
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "reward.txt").write_text(f"{reward}\n")
    (logs / "result.json").write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n")
    print(f"{verdict} metric={json.dumps(payload, sort_keys=True, separators=(',', ':'))}")


def main() -> int:
    server = None
    try:
        repo = None if os.environ.get("CLICKHOUSE_BINARY") else find_repo()
        binary = build_binary(repo)
        server = ClickHouse(binary)
        server.start()
        functional = check_functionality(server)
    except Exception as error:
        emit("FAIL(correctness)", 0, {"error": str(error)})
        if server is not None:
            server.close()
        return 1

    try:
        preserved, metrics = check_invariant(server)
        payload = {"functional": functional, "invariant": metrics}
        if preserved:
            emit("PASS(preserved)", 1, payload)
            return 0
        emit("FAIL(violated)", 0, payload)
        return 1
    except Exception as error:
        emit("FAIL(violated)", 0, {"functional": functional, "error": str(error)})
        return 1
    finally:
        server.close()


if __name__ == "__main__":
    sys.exit(main())
