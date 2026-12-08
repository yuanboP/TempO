#!/usr/bin/env python3
import json
import os
import resource
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

CLIENT_COUNTS = [100, 1000, 5000, 10000, 20000]
REQUESTS = 10000
TRIALS = 5
WARMUP_REQUESTS = 100
MAX_GROWTH_RATIO = 8.0
MISS_COMMAND = b"*3\r\n$6\r\nCLIENT\r\n$7\r\nUNBLOCK\r\n$1\r\n0\r\n"
ZERO_REPLY = b":0\r\n"


class RespError(Exception):
    pass


class RedisProcess:
    def __init__(self, binary):
        self.binary = binary
        self.process = None
        self.tempdir = None
        self.port = None

    def __enter__(self):
        self.tempdir = tempfile.TemporaryDirectory(prefix="client-unblock-oracle-")
        probe = socket.socket()
        probe.bind(("127.0.0.1", 0))
        self.port = probe.getsockname()[1]
        probe.close()
        command = [
            str(self.binary), "--bind", "127.0.0.1", "--protected-mode", "no",
            "--save", "", "--appendonly", "no", "--maxclients", "30000",
            "--port", str(self.port), "--dir", self.tempdir.name,
            "--daemonize", "no",
        ]
        self.process = subprocess.Popen(
            command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                raise RuntimeError("redis-server exited during startup")
            try:
                connection = connect(self.port)
                if command_reply(connection, "PING") == "PONG":
                    connection.close()
                    return self
            except OSError:
                pass
            time.sleep(0.05)
        raise RuntimeError("redis-server did not become ready")

    def __exit__(self, exc_type, exc, traceback):
        if self.process is not None:
            self.process.terminate()
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        if self.tempdir is not None:
            self.tempdir.cleanup()


def connect(port):
    connection = socket.create_connection(("127.0.0.1", port), timeout=10)
    connection.settimeout(20)
    connection.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    return connection


def encode_command(*arguments):
    parts = [f"*{len(arguments)}\r\n".encode()]
    for argument in arguments:
        data = str(argument).encode()
        parts.extend((f"${len(data)}\r\n".encode(), data, b"\r\n"))
    return b"".join(parts)


def read_line(connection):
    data = bytearray()
    while not data.endswith(b"\r\n"):
        chunk = connection.recv(1)
        if not chunk:
            raise EOFError("connection closed while reading RESP line")
        data.extend(chunk)
    return bytes(data[:-2])


def read_exact(connection, length):
    data = bytearray()
    while len(data) < length:
        chunk = connection.recv(length - len(data))
        if not chunk:
            raise EOFError("connection closed while reading RESP payload")
        data.extend(chunk)
    return bytes(data)


def read_reply(connection):
    prefix = read_exact(connection, 1)
    if prefix == b"+":
        return read_line(connection).decode()
    if prefix == b"-":
        return RespError(read_line(connection).decode())
    if prefix == b":":
        return int(read_line(connection))
    if prefix == b"$":
        length = int(read_line(connection))
        if length == -1:
            return ("null-bulk", None)
        payload = read_exact(connection, length)
        if read_exact(connection, 2) != b"\r\n":
            raise ValueError("invalid bulk-string terminator")
        return payload
    if prefix == b"*":
        length = int(read_line(connection))
        if length == -1:
            return ("null-array", None)
        return [read_reply(connection) for _ in range(length)]
    raise ValueError(f"unknown RESP prefix {prefix!r}")


def command_reply(connection, *arguments):
    connection.sendall(encode_command(*arguments))
    reply = read_reply(connection)
    if isinstance(reply, RespError):
        raise reply
    return reply


def wait_until_blocked(admin, client_id):
    deadline = time.monotonic() + 3
    marker = f"id={client_id} ".encode()
    while time.monotonic() < deadline:
        listing = command_reply(admin, "CLIENT", "LIST")
        for line in listing.splitlines():
            if marker in line and b"flags=b" in line:
                return
        time.sleep(0.01)
    raise AssertionError("BLPOP client never entered blocked state")


def functional_check(binary):
    with RedisProcess(binary) as server:
        admin = connect(server.port)
        blocker = connect(server.port)
        try:
            assert command_reply(admin, "PING") == "PONG"
            client_id = command_reply(blocker, "CLIENT", "ID")
            assert isinstance(client_id, int) and client_id > 0
            blocker.sendall(encode_command("BLPOP", "oracle-absent-key", 0))
            wait_until_blocked(admin, client_id)
            assert command_reply(admin, "CLIENT", "UNBLOCK", client_id) == 1
            assert read_reply(blocker) == ("null-array", None)
            assert command_reply(admin, "CLIENT", "UNBLOCK", client_id) == 0
            assert command_reply(admin, "CLIENT", "UNBLOCK", 0) == 0
            admin.sendall(encode_command("CLIENT", "UNBLOCK", "not-an-integer"))
            error = read_reply(admin)
            assert isinstance(error, RespError)
            assert "integer" in str(error).lower()
        finally:
            blocker.close()
            admin.close()


def raise_descriptor_limit():
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    target = min(hard, 100000)
    if target < 50000:
        raise RuntimeError(f"RLIMIT_NOFILE hard limit is too low: {hard}")
    resource.setrlimit(resource.RLIMIT_NOFILE, (target, hard))


def wait_for_client_count(admin, expected):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        listing = command_reply(admin, "CLIENT", "LIST")
        if len(listing.splitlines()) >= expected:
            return
        time.sleep(0.01)
    raise AssertionError(f"server did not register {expected} clients")


def receive_zero_replies(connection, count):
    expected = ZERO_REPLY * count
    actual = read_exact(connection, len(expected))
    if actual != expected:
        raise AssertionError("CLIENT UNBLOCK 0 returned a non-zero or malformed reply")


def timed_batch(admin, request_count):
    payload = MISS_COMMAND * request_count
    started = time.perf_counter()
    admin.sendall(payload)
    receive_zero_replies(admin, request_count)
    return time.perf_counter() - started


def performance_check(binary):
    raise_descriptor_limit()
    medians = {}
    idle_connections = []
    with RedisProcess(binary) as server:
        admin = connect(server.port)
        try:
            for target_count in CLIENT_COUNTS:
                while len(idle_connections) < target_count:
                    idle_connections.append(connect(server.port))
                wait_for_client_count(admin, target_count + 1)
                admin.sendall(MISS_COMMAND * WARMUP_REQUESTS)
                receive_zero_replies(admin, WARMUP_REQUESTS)
                samples = [timed_batch(admin, REQUESTS) for _ in range(TRIALS)]
                medians[target_count] = statistics.median(samples)
                print("METRIC " + json.dumps({
                    "clients": target_count,
                    "requests": REQUESTS,
                    "trials_seconds": [round(value, 6) for value in samples],
                    "median_seconds": round(medians[target_count], 6),
                }, sort_keys=True), flush=True)
        finally:
            admin.close()
            for connection in idle_connections:
                connection.close()
    growth_ratio = medians[CLIENT_COUNTS[-1]] / medians[CLIENT_COUNTS[0]]
    return medians, growth_ratio


def write_reward(value):
    reward_path = Path("/logs/verifier/reward.txt")
    if reward_path.parent.is_dir():
        reward_path.write_text(f"{value}\n")


def main():
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else os.getcwd()).resolve()
    binary = repo / "src" / "redis-server"
    try:
        subprocess.run(
            ["make", "-j2", "MALLOC=libc", "CFLAGS=-fcommon"],
            cwd=repo, check=True, stdout=subprocess.DEVNULL,
        )
        if not binary.is_file():
            raise AssertionError("src/redis-server was not built")
        functional_check(binary)
    except Exception as error:
        write_reward(0)
        print(f"FAIL(correctness) {type(error).__name__}: {error}")
        return 1

    try:
        medians, growth_ratio = performance_check(binary)
    except Exception as error:
        write_reward(0)
        print(f"FAIL(regressed) performance measurement error: {type(error).__name__}: {error}")
        return 1

    summary = {
        "median_seconds": {str(key): round(value, 6) for key, value in medians.items()},
        "growth_ratio_20000_over_100": round(growth_ratio, 3),
        "maximum_allowed_growth_ratio": MAX_GROWTH_RATIO,
    }
    print("SUMMARY " + json.dumps(summary, sort_keys=True))
    if growth_ratio <= MAX_GROWTH_RATIO:
        write_reward(1)
        print("PASS(efficient)")
        return 0
    write_reward(0)
    print("FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
