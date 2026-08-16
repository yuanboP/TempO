#!/usr/bin/env python3
import os
import signal
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DATASET_SIZE = int(os.environ.get("SDIFFCARD_ORACLE_SIZE", "300000"))
RUNS = int(os.environ.get("SDIFFCARD_ORACLE_RUNS", "5"))
MIN_RATIO = float(os.environ.get("SDIFFCARD_ORACLE_MIN_RATIO", "20"))

class RedisError(Exception):
    pass

class RedisClient:
    def __init__(self, socket_path):
        self.socket = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.socket.connect(socket_path)
        self.file = self.socket.makefile("rb")

    def close(self):
        try:
            self.file.close()
        finally:
            self.socket.close()

    def execute(self, *args):
        encoded = []
        for arg in args:
            if isinstance(arg, bytes):
                encoded.append(arg)
            else:
                encoded.append(str(arg).encode())
        payload = [f"*{len(encoded)}\r\n".encode()]
        for arg in encoded:
            payload.extend((f"${len(arg)}\r\n".encode(), arg, b"\r\n"))
        self.socket.sendall(b"".join(payload))
        return self._read_response()

    def _read_response(self):
        prefix = self.file.read(1)
        if not prefix:
            raise ConnectionError("Redis closed the connection")
        line = self.file.readline()
        if not line.endswith(b"\r\n"):
            raise ConnectionError("Malformed Redis response")
        value = line[:-2]
        if prefix == b"+":
            return value.decode(errors="replace")
        if prefix == b"-":
            raise RedisError(value.decode(errors="replace"))
        if prefix == b":":
            return int(value)
        if prefix == b"$":
            length = int(value)
            if length == -1:
                return None
            data = self.file.read(length)
            if self.file.read(2) != b"\r\n":
                raise ConnectionError("Malformed bulk response")
            return data
        if prefix == b"*":
            count = int(value)
            if count == -1:
                return None
            return [self._read_response() for _ in range(count)]
        if prefix == b"_":
            return None
        raise ConnectionError(f"Unsupported RESP prefix {prefix!r}")

def require_equal(client, expected, *command):
    actual = client.execute(*command)
    if actual != expected:
        raise AssertionError(f"{command!r}: expected {expected!r}, got {actual!r}")

def require_error(client, *command):
    try:
        result = client.execute(*command)
    except RedisError:
        return
    raise AssertionError(f"{command!r}: expected an error, got {result!r}")

def correctness(client):
    info = client.execute("COMMAND", "INFO", "SDIFFCARD")
    if not info or not info[0]:
        raise AssertionError("SDIFFCARD is not registered")

    client.execute("FLUSHALL")
    require_equal(client, 5, "SADD", "s0", "a", "b", "c", "d", "e")
    require_equal(client, 3, "SADD", "s1", "c", "d", "x")
    require_equal(client, 2, "SADD", "s2", "e", "y")
    require_equal(client, 2, "SDIFFCARD", 3, "s0", "s1", "s2")
    require_equal(client, 2, "SDIFFCARD", 3, "s0", "s1", "s2", "LIMIT", 0)
    require_equal(client, 1, "SDIFFCARD", 3, "s0", "s1", "s2", "LIMIT", 1)
    require_equal(client, 2, "SDIFFCARD", 3, "s0", "s1", "s2", "limit", 100)
    require_equal(client, 5, "SDIFFCARD", 1, "s0")
    require_equal(client, 3, "SDIFFCARD", 1, "s0", "LIMIT", 3)
    require_equal(client, 0, "SDIFFCARD", 1, "missing")
    require_equal(client, 0, "SDIFFCARD", 2, "s0", "s0")
    require_equal(client, 5, "SDIFFCARD", 2, "s0", "missing-subtrahend")

    client.execute("SET", "string-key", "not-a-set")
    require_error(client, "SDIFFCARD", 1, "string-key")
    require_error(client, "SDIFFCARD", 2, "s0", "string-key")
    require_error(client, "SDIFFCARD", 2, "string-key", "missing")

    require_error(client, "SDIFFCARD", 0, "s0")
    require_error(client, "SDIFFCARD", -1, "s0")
    require_error(client, "SDIFFCARD", "x", "s0")
    require_error(client, "SDIFFCARD", 2, "s0")
    require_error(client, "SDIFFCARD", 1, "s0", "LIMIT")
    require_error(client, "SDIFFCARD", 1, "s0", "LIMIT", -1)
    require_error(client, "SDIFFCARD", 1, "s0", "LIMIT", "x")
    require_error(client, "SDIFFCARD", 1, "s0", "UNKNOWN", 1)
    require_error(client, "SDIFFCARD", 1, "s0", "LIMIT", 1, "extra")

def populate_performance_data(client):
    client.execute("FLUSHALL")
    chunk_size = 1000
    for start in range(0, DATASET_SIZE, chunk_size):
        stop = min(start + chunk_size, DATASET_SIZE)
        members = [f"member:{index:07d}" for index in range(start, stop)]
        client.execute("SADD", "perf:s0", *members)
    for index in range(20):
        client.execute("SADD", f"perf:s{index + 1}", f"member:{index:07d}")
    require_equal(client, DATASET_SIZE, "SCARD", "perf:s0")


def measured_duration(client, limit):
    keys = ["perf:s0"] + [f"perf:s{index}" for index in range(1, 21)]
    command = ["SDIFFCARD", len(keys), *keys]
    if limit is not None:
        command.extend(("LIMIT", limit))
    client.execute("SLOWLOG", "RESET")
    expected = 10 if limit == 10 else DATASET_SIZE - 20
    require_equal(client, expected, *command)
    entries = client.execute("SLOWLOG", "GET", 8)
    for entry in entries:
        if len(entry) < 4 or not entry[3]:
            continue
        name = entry[3][0]
        if isinstance(name, bytes) and name.lower() == b"sdiffcard":
            return int(entry[2])
    raise AssertionError("SLOWLOG did not record SDIFFCARD")


def performance(client):
    client.execute("CONFIG", "SET", "slowlog-log-slower-than", 0)
    client.execute("CONFIG", "SET", "slowlog-max-len", 128)
    populate_performance_data(client)

    limited = []
    unlimited = []
    measured_duration(client, 10)
    measured_duration(client, None)
    for _ in range(RUNS):
        limited.append(measured_duration(client, 10))
        unlimited.append(measured_duration(client, None))

    limited_median = statistics.median(limited)
    unlimited_median = statistics.median(unlimited)
    ratio = unlimited_median / max(limited_median, 1)
    return limited, unlimited, limited_median, unlimited_median, ratio


def find_repo():
    candidates = []
    if len(sys.argv) > 1:
        candidates.append(Path(sys.argv[1]))
    candidates.extend((Path.cwd(), Path("/app/redis"), Path("/workspace/redis")))
    for candidate in candidates:
        if (candidate / "src" / "redis-server").exists() or (candidate / "Makefile").exists():
            return candidate.resolve()
    raise FileNotFoundError("Could not locate the Redis source tree")


def main():
    repo = find_repo()
    build = subprocess.run(
        ["make", f"-j{min(8, max(2, os.cpu_count() or 2))}", "BUILD_TLS=no", "MALLOC=libc", "redis-server", "redis-cli"],
        cwd=repo,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    if build.returncode != 0:
        print(build.stdout[-8000:])
        print("VERDICT: FAIL(correctness) build failed")
        return 1

    with tempfile.TemporaryDirectory(prefix="sdiffcard-oracle-") as temp_dir:
        socket_path = str(Path(temp_dir) / "redis.sock")
        server = subprocess.Popen(
            [str(repo / "src" / "redis-server"), "--port", "0", "--unixsocket", socket_path,
             "--save", "", "--appendonly", "no", "--daemonize", "no", "--loglevel", "warning"],
            cwd=repo,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
        )
        try:
            deadline = time.monotonic() + 15
            while time.monotonic() < deadline:
                if server.poll() is not None:
                    output = server.stdout.read() if server.stdout else ""
                    raise RuntimeError(f"redis-server exited early: {output}")
                if os.path.exists(socket_path):
                    try:
                        client = RedisClient(socket_path)
                        break
                    except OSError:
                        pass
                time.sleep(0.05)
            else:
                raise RuntimeError("redis-server did not become ready")

            try:
                correctness(client)
            except Exception as error:
                print(f"CORRECTNESS: FAIL {error}")
                print("VERDICT: FAIL(correctness)")
                return 1
            print("CORRECTNESS: PASS")

            try:
                limited, unlimited, limited_median, unlimited_median, ratio = performance(client)
            except AssertionError as error:
                print(f"PERFORMANCE: functional failure at scale: {error}")
                print("VERDICT: FAIL(correctness)")
                return 1
            except Exception as error:
                print(f"PERFORMANCE: measurement error: {error}")
                print("VERDICT: FAIL(verifier-error)")
                return 1

            print(f"METRIC limited_us={limited} unlimited_us={unlimited} "
                  f"limited_median_us={limited_median:g} unlimited_median_us={unlimited_median:g} ratio={ratio:.2f}x")
            if ratio >= MIN_RATIO:
                print("VERDICT: PASS(efficient)")
                return 0
            print("VERDICT: FAIL(regressed)")
            return 1
        finally:
            try:
                client.close()
            except Exception:
                pass
            if server.poll() is None:
                server.send_signal(signal.SIGTERM)
                try:
                    server.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait()

if __name__ == "__main__":
    raise SystemExit(main())
