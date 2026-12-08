#!/usr/bin/env python3
import argparse
import os
import resource
import shutil
import socket
import statistics
import subprocess
import tempfile
import time
from pathlib import Path


REQUEST = b"*3\r\n$6\r\nCLIENT\r\n$7\r\nUNBLOCK\r\n$1\r\n0\r\n"
REPLY = b":0\r\n"
PIPELINE_REQUESTS = 10_000
SMALL_CLIENTS = 100
LARGE_CLIENTS = 10_000
TRIALS = 5
PASS_MAX_RATIO = 3.0
REG_MIN_RATIO = 15.0
STABILITY_MAX = 2.0
MIN_SMALL_SECONDS = 0.02


class RespError(Exception):
    pass


class RespConnection:
    def __init__(self, port, timeout=5.0):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=timeout)
        self.sock.settimeout(timeout)
        self.buffer = bytearray()

    def close(self):
        self.sock.close()

    def send(self, *parts):
        encoded = []
        for part in parts:
            if isinstance(part, str):
                part = part.encode()
            encoded.append(part)
        request = bytearray(f"*{len(encoded)}\r\n".encode())
        for part in encoded:
            request.extend(f"${len(part)}\r\n".encode())
            request.extend(part)
            request.extend(b"\r\n")
        self.sock.sendall(request)

    def _read_exact(self, length):
        while len(self.buffer) < length:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("connection closed")
            self.buffer.extend(chunk)
        data = bytes(self.buffer[:length])
        del self.buffer[:length]
        return data

    def _read_line(self):
        while True:
            marker = self.buffer.find(b"\r\n")
            if marker >= 0:
                line = bytes(self.buffer[:marker])
                del self.buffer[: marker + 2]
                return line
            chunk = self.sock.recv(65536)
            if not chunk:
                raise EOFError("connection closed")
            self.buffer.extend(chunk)

    def read(self):
        prefix = self._read_exact(1)
        if prefix == b"+":
            return ("simple", self._read_line().decode(errors="replace"))
        if prefix == b"-":
            return ("error", self._read_line().decode(errors="replace"))
        if prefix == b":":
            return ("integer", int(self._read_line()))
        if prefix == b"$":
            length = int(self._read_line())
            if length == -1:
                return ("bulk", None)
            payload = self._read_exact(length)
            if self._read_exact(2) != b"\r\n":
                raise RespError("invalid bulk terminator")
            return ("bulk", payload)
        if prefix == b"*":
            count = int(self._read_line())
            if count == -1:
                return ("array", None)
            return ("array", [self.read() for _ in range(count)])
        raise RespError(f"unknown RESP prefix {prefix!r}")

    def command(self, *parts):
        self.send(*parts)
        return self.read()


def set_reward(value):
    reward_dir = Path("/logs/verifier")
    if reward_dir.is_dir():
        (reward_dir / "reward.txt").write_text(f"{value}\n")


def verdict(kind, detail, exit_code=1):
    set_reward(1 if kind == "PASS(efficient)" else 0)
    print(detail)
    print(kind)
    raise SystemExit(exit_code)


def build(repo):
    command = ["make", "-C", str(repo), "-j2", "MALLOC=libc", "CFLAGS=-fcommon -O2"]
    result = subprocess.run(command, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode != 0:
        tail = "\n".join(result.stdout.splitlines()[-40:])
        verdict("FAIL(correctness)", f"metric=build_failed\n{tail}")


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def start_server(repo, port, workdir):
    command = [
        str(repo / "src/redis-server"),
        "--bind", "127.0.0.1",
        "--protected-mode", "no",
        "--save", "",
        "--appendonly", "no",
        "--maxclients", "30000",
        "--port", str(port),
        "--dir", str(workdir),
    ]
    log = open(workdir / "redis.log", "wb")
    process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT)
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        if process.poll() is not None:
            log.close()
            text = (workdir / "redis.log").read_text(errors="replace")
            verdict("FAIL(correctness)", f"metric=server_start_failed\n{text[-4000:]}")
        try:
            probe = RespConnection(port, timeout=0.2)
            response = probe.command("PING")
            probe.close()
            if response == ("simple", "PONG"):
                return process, log
        except (OSError, EOFError, RespError):
            time.sleep(0.05)
    process.terminate()
    log.close()
    verdict("FAIL(correctness)", "metric=server_start_timeout")


def check_correctness(port):
    admin = RespConnection(port)
    blocked = RespConnection(port)
    try:
        response_type, client_id = blocked.command("CLIENT", "ID")
        if response_type != "integer" or client_id <= 0:
            raise AssertionError(f"CLIENT ID returned {(response_type, client_id)!r}")

        blocked.send("BLPOP", "harbor:missing-key", "0")
        deadline = time.monotonic() + 3
        unblocked = None
        while time.monotonic() < deadline:
            unblocked = admin.command("CLIENT", "UNBLOCK", str(client_id))
            if unblocked == ("integer", 1):
                break
            if unblocked != ("integer", 0):
                raise AssertionError(f"CLIENT UNBLOCK returned {unblocked!r}")
            time.sleep(0.01)
        if unblocked != ("integer", 1):
            raise AssertionError("CLIENT UNBLOCK never released the blocked client")
        if blocked.read() != ("array", None):
            raise AssertionError("released BLPOP did not receive its timeout reply")
        if admin.command("CLIENT", "UNBLOCK", str(client_id)) != ("integer", 0):
            raise AssertionError("CLIENT UNBLOCK did not return 0 for an unblocked client")
        invalid = admin.command("CLIENT", "UNBLOCK", "not-an-integer")
        if invalid[0] != "error" or "integer" not in invalid[1].lower():
            raise AssertionError(f"non-integer client ID returned {invalid!r}")
    finally:
        admin.close()
        blocked.close()


def open_clients(port, count):
    clients = []
    try:
        for _ in range(count):
            sock = socket.create_connection(("127.0.0.1", port), timeout=5.0)
            sock.settimeout(5.0)
            clients.append(sock)
    except Exception:
        for sock in clients:
            sock.close()
        raise
    return clients


def pipeline_trial(port, requests=PIPELINE_REQUESTS):
    connection = socket.create_connection(("127.0.0.1", port), timeout=30.0)
    connection.settimeout(30.0)
    expected = REPLY * requests
    received = bytearray()
    start = time.perf_counter()
    try:
        connection.sendall(REQUEST * requests)
        while len(received) < len(expected):
            chunk = connection.recv(65536)
            if not chunk:
                raise EOFError("connection closed during performance trial")
            received.extend(chunk)
    finally:
        connection.close()
    elapsed = time.perf_counter() - start
    if bytes(received) != expected:
        raise AssertionError("unexpected CLIENT UNBLOCK pipeline response")
    return elapsed


def measure(port, requests=PIPELINE_REQUESTS):
    return statistics.median(pipeline_trial(port, requests) for _ in range(TRIALS))


def raise_file_limit():
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    wanted = min(hard, 30000)
    if soft < wanted:
        resource.setrlimit(resource.RLIMIT_NOFILE, (wanted, hard))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", type=Path, default=Path("/app/redis"))
    args = parser.parse_args()
    repo = args.repo.resolve()
    if not (repo / "src/redis-server").exists():
        verdict("FAIL(correctness)", f"metric=missing_repo repo={repo}")

    raise_file_limit()
    build(repo)
    port = free_port()
    workdir = Path(tempfile.mkdtemp(prefix="redis-unblock-oracle-"))
    server = None
    log = None
    clients = []
    try:
        server, log = start_server(repo, port, workdir)
        check_correctness(port)
        clients.extend(open_clients(port, SMALL_CLIENTS))
        pipeline_requests = PIPELINE_REQUESTS
        small_seconds = measure(port, pipeline_requests)
        for _ in range(2):
            if small_seconds >= MIN_SMALL_SECONDS:
                break
            pipeline_requests *= 5
            small_seconds = measure(port, pipeline_requests)
        extra = open_clients(port, LARGE_CLIENTS - SMALL_CLIENTS)
        clients.extend(extra)
        large_seconds = measure(port, pipeline_requests)
        for sock in extra:
            sock.close()
        clients[:] = clients[: SMALL_CLIENTS]
        small_again = measure(port, pipeline_requests)
        growth_ratio = large_seconds / max(small_seconds, 1e-9)
        stability = max(small_seconds, small_again) / max(
            min(small_seconds, small_again), 1e-9
        )
        detail = (
            f"metric=client_unblock_growth_ratio value={growth_ratio:.3f} "
            f"small_seconds={small_seconds:.6f} large_seconds={large_seconds:.6f} "
            f"small_again_seconds={small_again:.6f} stability={stability:.3f} "
            f"small_clients={SMALL_CLIENTS} large_clients={LARGE_CLIENTS} "
            f"pipeline_requests={pipeline_requests} "
            f"pass_max_ratio={PASS_MAX_RATIO} reg_min_ratio={REG_MIN_RATIO}"
        )
        if small_seconds < MIN_SMALL_SECONDS:
            verdict("FAIL(correctness)", detail + "\nnote=timing floor violated")
        if stability > STABILITY_MAX:
            verdict("FAIL(correctness)", detail + "\nnote=unstable timing environment")
        if growth_ratio >= REG_MIN_RATIO:
            verdict("FAIL(regressed)", detail)
        if growth_ratio <= PASS_MAX_RATIO:
            verdict("PASS(efficient)", detail, exit_code=0)
        verdict("FAIL(correctness)", detail + "\nnote=growth ratio in guard band; indeterminate")
    except Exception as error:
        verdict("FAIL(correctness)", f"metric=oracle_error detail={type(error).__name__}: {error}")
    finally:
        for sock in clients:
            sock.close()
        if server is not None:
            server.terminate()
            try:
                server.wait(timeout=5)
            except subprocess.TimeoutExpired:
                server.kill()
                server.wait()
        if log is not None and not log.closed:
            log.close()
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    main()
