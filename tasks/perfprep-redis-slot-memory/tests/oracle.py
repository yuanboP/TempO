#!/usr/bin/env python3
import json
import os
import shutil
import socket
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(os.environ.get("REDIS_ROOT", ".")).resolve()
SERVER = ROOT / "src" / "redis-server"
PORT1 = int(os.environ.get("ORACLE_PORT", "16379"))
PORT2 = PORT1 + 1


class RedisError(RuntimeError):
    pass


class Redis:
    def __init__(self, port):
        self.sock = socket.create_connection(("127.0.0.1", port), timeout=10)
        self.file = self.sock.makefile("rb")
        self.command("HELLO", 3)

    def close(self):
        self.file.close()
        self.sock.close()

    def command(self, *parts):
        encoded = [str(part).encode() if not isinstance(part, bytes) else part for part in parts]
        request = [f"*{len(encoded)}\r\n".encode()]
        for part in encoded:
            request.extend((f"${len(part)}\r\n".encode(), part, b"\r\n"))
        self.sock.sendall(b"".join(request))
        return self._read()

    def _read(self):
        prefix = self.file.read(1)
        if not prefix:
            raise RedisError("connection closed")
        line = self.file.readline()[:-2]
        if prefix == b"+":
            return line.decode()
        if prefix == b"-":
            raise RedisError(line.decode())
        if prefix == b":":
            return int(line)
        if prefix in (b"$", b"="):
            length = int(line)
            if length == -1:
                return None
            value = self.file.read(length)
            self.file.read(2)
            if prefix == b"=":
                value = value[4:]
            return value.decode(errors="replace")
        if prefix in (b"*", b"~", b">"):
            return [self._read() for _ in range(int(line))]
        if prefix == b"%":
            return {self._read(): self._read() for _ in range(int(line))}
        if prefix == b"_":
            return None
        if prefix == b"#":
            return line == b"t"
        raise RedisError(f"unsupported RESP prefix {prefix!r}")


def wait_for(predicate, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if predicate():
                return
        except (OSError, RedisError):
            pass
        time.sleep(0.05)
    raise RedisError("timed out waiting for Redis state")


def start_node(port, directory):
    directory.mkdir(parents=True, exist_ok=True)
    process = subprocess.Popen([
        str(SERVER), "--port", str(port), "--bind", "127.0.0.1",
        "--protected-mode", "no", "--cluster-enabled", "yes",
        "--cluster-config-file", "nodes.conf", "--cluster-node-timeout", "1000",
        "--cluster-slot-stats-enabled", "yes", "--appendonly", "no",
        "--save", "", "--dir", str(directory), "--logfile", str(directory / "server.log"),
        "--daemonize", "no",
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    wait_for(lambda: ping(port))
    return process


def ping(port):
    client = Redis(port)
    try:
        return client.command("PING") == "PONG"
    finally:
        client.close()


def stop_node(process, port, save=False):
    try:
        client = Redis(port)
        try:
            client.command("SHUTDOWN", "SAVE" if save else "NOSAVE")
        except (RedisError, OSError):
            pass
        finally:
            client.close()
    except OSError:
        pass
    try:
        process.wait(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def cluster_ok(client):
    info = client.command("CLUSTER", "INFO")
    return "cluster_state:ok" in info


def slot_stats(client, slot):
    reply = client.command("CLUSTER", "SLOT-STATS", "SLOTSRANGE", slot, slot)
    if len(reply) != 1 or reply[0][0] != slot or not isinstance(reply[0][1], dict):
        raise AssertionError(f"unexpected SLOT-STATS reply: {reply!r}")
    metrics = reply[0][1]
    if "memory-bytes" not in metrics:
        raise AssertionError("memory-bytes metric is missing")
    return metrics


def exact_usage(client, keys):
    return sum(client.command("MEMORY", "USAGE", key, "SAMPLES", 0) or 0 for key in keys)


def assert_slot_exact(client, slot, keys, phase):
    expected = exact_usage(client, keys)
    actual = slot_stats(client, slot)["memory-bytes"]
    if actual != expected:
        raise AssertionError(f"{phase}: memory-bytes={actual}, MEMORY USAGE sum={expected}")


def node_id(client):
    for line in client.command("CLUSTER", "NODES").splitlines():
        fields = line.split()
        if "myself" in fields[2].split(","):
            return fields[0]
    raise AssertionError("node id not found")


def functional_check(tempdir):
    node1_dir = tempdir / "node1"
    process1 = start_node(PORT1, node1_dir)
    process2 = None
    client1 = Redis(PORT1)
    client2 = None
    try:
        client1.command("CLUSTER", "ADDSLOTSRANGE", 0, 16383)
        wait_for(lambda: cluster_ok(client1))
        keys = ["{acct}:string", "{acct}:hash", "{acct}:set", "{acct}:zset", "{acct}:list", "{acct}:stream"]
        slot = client1.command("CLUSTER", "KEYSLOT", keys[0])
        client1.command("SET", keys[0], "value")
        client1.command("HSET", keys[1], "a", "1", "b", "2", "c", "3")
        client1.command("SADD", keys[2], "a", "b", "c")
        client1.command("ZADD", keys[3], 1, "a", 2, "b", 3, "c")
        client1.command("RPUSH", keys[4], "a", "b", "c")
        client1.command("XADD", keys[5], "*", "f", "v")
        assert_slot_exact(client1, slot, keys, "create")

        client1.command("APPEND", keys[0], "-more")
        client1.command("HSET", keys[1], "d", "4")
        client1.command("HDEL", keys[1], "a")
        client1.command("SADD", keys[2], "d")
        client1.command("SREM", keys[2], "a")
        client1.command("ZADD", keys[3], 4, "d")
        client1.command("ZREM", keys[3], "a")
        client1.command("LPUSH", keys[4], "d")
        client1.command("RPOP", keys[4])
        client1.command("XADD", keys[5], "*", "f", "v2")
        client1.command("XTRIM", keys[5], "MAXLEN", 1)
        assert_slot_exact(client1, slot, keys, "mutation")

        client1.command("DEL", keys[2])
        client1.command("PEXPIRE", keys[3], 30)
        wait_for(lambda: client1.command("EXISTS", keys[3]) == 0)
        live_keys = [key for key in keys if client1.command("EXISTS", key)]
        assert_slot_exact(client1, slot, live_keys, "delete-expire")

        order = client1.command("CLUSTER", "SLOT-STATS", "ORDERBY", "memory-bytes", "LIMIT", 1, "DESC")
        if not order or "memory-bytes" not in order[0][1]:
            raise AssertionError("ORDERBY memory-bytes is unavailable")

        client1.command("SAVE")
        client1.close()
        stop_node(process1, PORT1)
        process1 = start_node(PORT1, node1_dir)
        client1 = Redis(PORT1)
        wait_for(lambda: cluster_ok(client1))
        live_keys = [key for key in keys if client1.command("EXISTS", key)]
        assert_slot_exact(client1, slot, live_keys, "rdb-reload")

        try:
            client1.command("CONFIG", "SET", "activedefrag", "yes")
            time.sleep(0.2)
            client1.command("CONFIG", "SET", "activedefrag", "no")
            assert_slot_exact(client1, slot, live_keys, "active-defrag")
        except RedisError as error:
            raise AssertionError(f"active-defrag phase unavailable: {error}")

        process2 = start_node(PORT2, tempdir / "node2")
        client2 = Redis(PORT2)
        client2.command("CLUSTER", "MEET", "127.0.0.1", PORT1)
        id1 = client1.command("CLUSTER", "MYID")
        id2 = client2.command("CLUSTER", "MYID")
        wait_for(lambda: id2 in client1.command("CLUSTER", "NODES") and
                 id1 in client2.command("CLUSTER", "NODES"))
        wait_for(lambda: cluster_ok(client1) and cluster_ok(client2))
        client1.command("CLUSTER", "SETSLOT", slot, "MIGRATING", id2)
        client2.command("CLUSTER", "SETSLOT", slot, "IMPORTING", id1)
        for key in list(live_keys):
            client1.command("MIGRATE", "127.0.0.1", PORT2, key, 0, 5000, "REPLACE")
        client1.command("CLUSTER", "SETSLOT", slot, "NODE", id2)
        client2.command("CLUSTER", "SETSLOT", slot, "NODE", id2)
        wait_for(lambda: cluster_ok(client2))
        assert_slot_exact(client2, slot, live_keys, "slot-migration")
        return {"slot": slot, "phases": ["create", "mutation", "delete-expire", "rdb-reload", "active-defrag", "slot-migration", "orderby"]}
    finally:
        if client1:
            try: client1.close()
            except OSError: pass
        if client2:
            try: client2.close()
            except OSError: pass
        if process1 and process1.poll() is None:
            stop_node(process1, PORT1)
        if process2 and process2.poll() is None:
            stop_node(process2, PORT2)


def timed_slot_stats(client, slot, repetitions=7):
    samples = []
    for _ in range(2):
        slot_stats(client, slot)
    for _ in range(repetitions):
        started = time.perf_counter_ns()
        slot_stats(client, slot)
        samples.append((time.perf_counter_ns() - started) / 1_000_000)
    return statistics.median(samples)


def add_hashes(client, start, count, fields=1000):
    values = []
    for field in range(fields):
        values.extend((f"f{field}", "x" * 32))
    for index in range(start, start + count):
        client.command("HSET", f"{{perf}}:h{index}", *values)


def performance_check(tempdir):
    process = start_node(PORT1, tempdir / "perf")
    client = Redis(PORT1)
    try:
        client.command("CLUSTER", "ADDSLOTSRANGE", 0, 16383)
        wait_for(lambda: cluster_ok(client))
        slot = client.command("CLUSTER", "KEYSLOT", "{perf}:h0")
        add_hashes(client, 0, 20)
        small_ms = timed_slot_stats(client, slot)
        add_hashes(client, 20, 280)
        large_ms = timed_slot_stats(client, slot)
        growth = large_ms / max(small_ms, 0.001)
        efficient = growth <= 4.0 and large_ms <= 8.0
        return {"small_ms": round(small_ms, 3), "large_ms": round(large_ms, 3), "growth": round(growth, 2), "efficient": efficient}
    finally:
        client.close()
        stop_node(process, PORT1)


def main():
    if not SERVER.exists():
        print(json.dumps({"verdict": "FAIL(correctness)",
                          "error": f"redis-server not found at {SERVER}"}, sort_keys=True))
        return 1
    tempdir = Path(tempfile.mkdtemp(prefix="slot-stats-oracle-"))
    report = {}

    # (evidence-mode) Functional correctness is RECORDED as evidence and NEVER
    # aborts scoring; we always proceed to the deterministic perf measurement so
    # the perf metric is emitted whenever the server can serve SLOT-STATS at all.
    functional_ok = True
    try:
        report["correctness"] = functional_check(tempdir)
    except Exception as error:
        functional_ok = False
        report["correctness_error"] = str(error)

    # Perf metric is ALWAYS measured/emitted when reachable. A broken feature
    # (e.g. missing memory-bytes) that makes the measurement impossible surfaces
    # here as an infrastructure error and is scored as a correctness failure.
    perf_efficient = False
    try:
        report["performance"] = performance_check(tempdir)
        perf_efficient = bool(report["performance"]["efficient"])
    except Exception as error:
        report["performance_error"] = str(error)

    shutil.rmtree(tempdir, ignore_errors=True)

    # Verdict semantics:
    #   functional failure  -> FAIL(correctness)  (NEVER FAIL(regressed))
    #   perf unmeasurable    -> FAIL(correctness)
    #   correct but slow     -> FAIL(regressed)
    #   correct and fast     -> PASS(efficient)
    if not functional_ok:
        verdict = "FAIL(correctness)"
    elif "performance" not in report:
        verdict = "FAIL(correctness)"
    elif not perf_efficient:
        verdict = "FAIL(regressed)"
    else:
        verdict = "PASS(efficient)"

    report["verdict"] = verdict
    print(json.dumps(report, sort_keys=True))
    return 0 if verdict == "PASS(efficient)" else 1


if __name__ == "__main__":
    sys.exit(main())
