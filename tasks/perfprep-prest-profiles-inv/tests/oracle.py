#!/usr/bin/env python3
import concurrent.futures
import getpass
import json
import os
import pwd
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

REQUESTS = 20
POOL_LIMIT = 2
LOCK_KEY = 424242


def emit(verdict: str, metric: str, reward: int) -> None:
    print(f"{verdict} metric={metric}", flush=True)
    try:
        logs = Path("/logs/verifier")
        logs.mkdir(parents=True, exist_ok=True)
        (logs / "reward.txt").write_text(f"{reward}\n")
    except OSError:
        pass


def fail_correctness(detail: str) -> None:
    emit("FAIL(correctness)", detail.replace("\n", " ")[:500], 0)
    raise SystemExit(1)


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def locate_repo() -> Path:
    candidates = [
        os.environ.get("TASK_REPO"),
        "/app/prest",
        "/workspace/prest",
        os.getcwd(),
    ]
    for candidate in candidates:
        if candidate and (Path(candidate) / "go.mod").is_file():
            return Path(candidate).resolve()
    fail_correctness("repository_not_found")
    raise AssertionError


def postgres_bin_dir() -> Path:
    explicit = os.environ.get("PGBIN")
    if explicit and (Path(explicit) / "postgres").is_file():
        return Path(explicit)
    pg_config = shutil.which("pg_config")
    if pg_config:
        result = subprocess.run(
            [pg_config, "--bindir"], text=True, capture_output=True, check=True
        )
        return Path(result.stdout.strip())
    matches = sorted(Path("/usr/lib/postgresql").glob("*/bin/postgres"), reverse=True)
    if matches:
        return matches[0].parent
    fail_correctness("postgres_binaries_not_found")
    raise AssertionError


def http_json(url: str, timeout: float = 10.0):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return response.status, json.loads(response.read().decode())


def main() -> None:
    repo = locate_repo()
    pg_bin = postgres_bin_dir()
    workspace = Path(tempfile.mkdtemp(prefix="prest-oracle-"))
    pgdata = workspace / "pgdata"
    pgsocket = workspace / "pgsocket"
    pgsocket.mkdir()
    postgres_started = False
    server = None
    lock_holder = None
    server_log = (workspace / "prestd.log").open("w+")
    lock_log = (workspace / "lock.log").open("w+")

    run_as_postgres = os.geteuid() == 0
    if run_as_postgres:
        postgres_user = "postgres"
        postgres_uid = pwd.getpwnam(postgres_user).pw_uid
        postgres_gid = pwd.getpwnam(postgres_user).pw_gid
        os.chown(workspace, postgres_uid, postgres_gid)
        os.chown(pgsocket, postgres_uid, postgres_gid)
    else:
        postgres_user = getpass.getuser()

    def pg_os_command(args):
        command = [str(pg_bin / args[0]), *args[1:]]
        if run_as_postgres:
            return ["runuser", "-u", "postgres", "--", *command]
        return command

    pg_port = free_port()
    http_port = free_port()

    def psql(sql: str, database: str = "postgres", tuples: bool = True, user: str | None = None) -> str:
        command = [
            str(pg_bin / "psql"),
            "-h", "127.0.0.1",
            "-p", str(pg_port),
            "-U", user or postgres_user,
            "-d", database,
            "-v", "ON_ERROR_STOP=1",
        ]
        if tuples:
            command.extend(["-A", "-t", "-q"])
        result = subprocess.run(
            command,
            input=sql,
            text=True,
            capture_output=True,
            timeout=20,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip() or result.stdout.strip())
        return result.stdout.strip()

    try:
        build_env = os.environ.copy()
        build = subprocess.run(
            ["go", "build", "-o", str(workspace / "prestd"), "./cmd/prestd"],
            cwd=repo,
            env=build_env,
            text=True,
            capture_output=True,
            timeout=180,
        )
        if build.returncode != 0:
            fail_correctness("build_failed=" + (build.stderr or build.stdout)[-400:])

        init = subprocess.run(
            pg_os_command([
                "initdb", "-D", str(pgdata), "--auth=trust", "--no-locale", "--encoding=UTF8"
            ]),
            text=True,
            capture_output=True,
            timeout=90,
        )
        if init.returncode != 0:
            fail_correctness("initdb_failed=" + (init.stderr or init.stdout)[-400:])

        start = subprocess.run(
            pg_os_command([
                "pg_ctl", "-D", str(pgdata), "-l", str(workspace / "postgres.log"),
                "-o", f"-h 127.0.0.1 -p {pg_port} -k {pgsocket}", "-w", "start"
            ]),
            text=True,
            capture_output=True,
            timeout=30,
        )
        if start.returncode != 0:
            fail_correctness("postgres_start_failed=" + (start.stderr or start.stdout)[-400:])
        postgres_started = True

        psql("CREATE ROLE prest_app LOGIN; CREATE DATABASE prest_alpha OWNER prest_app; CREATE DATABASE prest_beta OWNER prest_app;", tuples=False)
        psql(
            """
            CREATE TABLE items(id integer PRIMARY KEY, label text NOT NULL);
            INSERT INTO items VALUES (1, 'alpha');
            CREATE FUNCTION wait_for_gate() RETURNS boolean LANGUAGE plpgsql AS $$
            BEGIN
              PERFORM pg_advisory_lock(424242);
              PERFORM pg_advisory_unlock(424242);
              RETURN true;
            END;
            $$;
            CREATE VIEW blocked_items AS
              SELECT id, label, wait_for_gate() AS passed FROM items;
            """,
            database="prest_alpha",
            tuples=False,
            user="prest_app",
        )
        psql(
            "CREATE TABLE items(id integer PRIMARY KEY, label text NOT NULL); INSERT INTO items VALUES (1, 'beta');",
            database="prest_beta",
            tuples=False,
            user="prest_app",
        )

        config = workspace / "prest.toml"
        config.write_text(
            f"""[http]
port = {http_port}
timeout = 60

[pg]
host = "127.0.0.1"
port = {pg_port}
user = "prest_app"
database = "prest_alpha"
single = false
maxopenconn = {POOL_LIMIT}
maxidleconn = {POOL_LIMIT}
ssl.mode = "disable"

[access]
restrict = false

[[databases]]
alias = "alpha"
host = "127.0.0.1"
port = {pg_port}
user = "prest_app"
database = "prest_alpha"
maxopenconn = {POOL_LIMIT}
maxidleconn = {POOL_LIMIT}
ssl.mode = "disable"

[[databases]]
alias = "beta"
host = "127.0.0.1"
port = {pg_port}
user = "prest_app"
database = "prest_beta"
ssl.mode = "disable"
"""
        )

        server_env = os.environ.copy()
        server_env["PREST_CONF"] = str(config)
        server = subprocess.Popen(
            [str(workspace / "prestd")],
            cwd=repo,
            env=server_env,
            stdout=server_log,
            stderr=subprocess.STDOUT,
        )
        base_url = f"http://127.0.0.1:{http_port}"
        for _ in range(100):
            if server.poll() is not None:
                server_log.seek(0)
                fail_correctness("server_exited=" + server_log.read()[-400:])
            try:
                with urllib.request.urlopen(base_url + "/_health", timeout=1) as response:
                    if response.status == 200:
                        break
            except (OSError, urllib.error.URLError):
                time.sleep(0.1)
        else:
            fail_correctness("server_not_ready")

        status_alpha, alpha = http_json(base_url + "/alpha/public/items")
        status_beta, beta = http_json(base_url + "/beta/public/items")
        if status_alpha != 200 or alpha != [{"id": 1, "label": "alpha"}]:
            fail_correctness(f"alpha_route_bad={alpha}")
        if status_beta != 200 or beta != [{"id": 1, "label": "beta"}]:
            fail_correctness(f"beta_route_bad={beta}")
        try:
            urllib.request.urlopen(base_url + "/unknown/public/items", timeout=5)
            fail_correctness("unknown_alias_accepted")
        except urllib.error.HTTPError as error:
            if error.code != 400:
                fail_correctness(f"unknown_alias_status={error.code}")

        lock_holder = subprocess.Popen(
            [
                str(pg_bin / "psql"), "-h", "127.0.0.1", "-p", str(pg_port),
                "-U", postgres_user, "-d", "prest_alpha", "-v", "ON_ERROR_STOP=1",
                "-c", f"SELECT pg_advisory_lock({LOCK_KEY}); SELECT pg_sleep(120);",
            ],
            stdout=lock_log,
            stderr=subprocess.STDOUT,
        )
        for _ in range(50):
            held = int(psql(
                "SELECT count(*) FROM pg_locks l JOIN pg_stat_activity a USING(pid) "
                "WHERE l.locktype='advisory' AND l.granted AND a.datname='prest_alpha' "
                "AND a.usename='" + postgres_user.replace("'", "''") + "';"
            ) or "0")
            if held >= 1:
                break
            if lock_holder.poll() is not None:
                fail_correctness("lock_holder_exited")
            time.sleep(0.1)
        else:
            fail_correctness("lock_not_acquired")

        barrier = threading.Barrier(REQUESTS + 1)

        def blocked_request(_index: int):
            barrier.wait(timeout=10)
            return http_json(base_url + "/alpha/public/blocked_items", timeout=30)

        executor = concurrent.futures.ThreadPoolExecutor(max_workers=REQUESTS)
        futures = [executor.submit(blocked_request, index) for index in range(REQUESTS)]
        barrier.wait(timeout=10)

        peak_sessions = 0
        deadline = time.time() + 6
        while time.time() < deadline:
            sessions = int(psql(
                "SELECT count(*) FROM pg_stat_activity "
                "WHERE datname='prest_alpha' AND usename='prest_app';"
            ) or "0")
            peak_sessions = max(peak_sessions, sessions)
            if sessions >= REQUESTS:
                break
            time.sleep(0.1)

        escaped_user = postgres_user.replace("'", "''")
        psql(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
            f"WHERE datname='prest_alpha' AND usename='{escaped_user}' "
            "AND pid <> pg_backend_pid();"
        )
        if lock_holder.poll() is None:
            try:
                lock_holder.wait(timeout=5)
            except subprocess.TimeoutExpired:
                lock_holder.terminate()

        results = []
        try:
            for future in futures:
                results.append(future.result(timeout=20))
        except Exception as error:
            fail_correctness(f"concurrent_requests_failed={error}")
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

        for status, body in results:
            if status != 200 or body != [{"id": 1, "label": "alpha", "passed": True}]:
                fail_correctness(f"blocked_route_bad={body}")

        metric = f"max_alias_sessions={peak_sessions} limit={POOL_LIMIT} requests={REQUESTS}"
        if peak_sessions > POOL_LIMIT:
            emit("FAIL(violated)", metric, 0)
            raise SystemExit(1)
        emit("PASS(preserved)", metric, 1)
    except SystemExit:
        raise
    except Exception as error:
        fail_correctness(f"oracle_error={type(error).__name__}:{error}")
    finally:
        if lock_holder is not None and lock_holder.poll() is None:
            lock_holder.terminate()
            try:
                lock_holder.wait(timeout=2)
            except subprocess.TimeoutExpired:
                lock_holder.kill()
        if server is not None and server.poll() is None:
            server.send_signal(signal.SIGTERM)
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
        if postgres_started:
            subprocess.run(
                pg_os_command(["pg_ctl", "-D", str(pgdata), "-m", "immediate", "-w", "stop"]),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=20,
                check=False,
            )
        server_log.close()
        lock_log.close()
        shutil.rmtree(workspace, ignore_errors=True)


if __name__ == "__main__":
    main()
