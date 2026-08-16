#!/usr/bin/env python3
import json
import os
import resource
import signal
import socket
import ssl
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

TIMEOUT_SECONDS = 900
PERF_SIZES = (1000, 2000, 5000)
PERF_REPEATS = 5
PERF_BATCH = 3
MAX_ENABLED_TO_CONTROL = 2.5
MAX_ENABLED_GROWTH = 3.5


class VerifierError(RuntimeError):
    pass


class CandidateError(RuntimeError):
    pass


def write_reward(value: int) -> None:
    reward = Path("/logs/verifier/reward.txt")
    try:
        reward.parent.mkdir(parents=True, exist_ok=True)
        reward.write_text(f"{value}\n")
    except OSError:
        pass


def verdict(kind: str, message: str, metrics=None) -> int:
    payload = {"verdict": kind, "message": message}
    if metrics is not None:
        payload["metrics"] = metrics
    print(json.dumps(payload, sort_keys=True))
    print(f"VERDICT: {kind}")
    write_reward(1 if kind == "PASS(efficient)" else 0)
    return 0 if kind == "PASS(efficient)" else 1


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def command_env(home: Path) -> dict:
    env = os.environ.copy()
    env.update(
        {
            "HOME": str(home),
            "XDG_DATA_HOME": str(home / "data"),
            "XDG_CONFIG_HOME": str(home / "config"),
            "GOMAXPROCS": "1",
        }
    )
    return env


def run_checked(args, cwd: Path, env: dict, timeout=120, input_text=None):
    try:
        return subprocess.run(
            args,
            cwd=cwd,
            env=env,
            input=input_text,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise CandidateError(f"command timed out after {timeout}s: {args[0]} {args[1]}") from error


def stop_process(process: subprocess.Popen) -> None:
    if process.poll() is not None:
        return
    try:
        os.killpg(process.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        process.wait(timeout=3)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            return
        process.wait(timeout=3)


def tls_observations(binary: Path, config: Path, cwd: Path, env: dict, port: int, hosts, adapter=None, timeout=45):
    args = [str(binary), "run", "--config", str(config)]
    if adapter:
        args.extend(["--adapter", adapter])
    log_path = cwd / f"{config.name}.run.log"
    observations = {}
    with log_path.open("w+") as log:
        try:
            process = subprocess.Popen(
                args,
                cwd=cwd,
                env=env,
                text=True,
                stdout=subprocess.DEVNULL,
                stderr=log,
                start_new_session=True,
            )
        except OSError as error:
            raise CandidateError(f"could not start candidate binary: {error}") from error
        try:
            context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            for index, host in enumerate(hosts):
                deadline = time.monotonic() + timeout
                last_error = None
                while time.monotonic() < deadline:
                    if process.poll() is not None:
                        log.flush()
                        log.seek(0)
                        raise CandidateError(f"Caddy exited before serving {host}; output={log.read()[-4000:]}")
                    try:
                        with socket.create_connection(("127.0.0.1", port), timeout=2) as raw:
                            with context.wrap_socket(raw, server_hostname=host) as connection:
                                certificate = connection.getpeercert(binary_form=True)
                                connection.sendall(
                                    f"GET / HTTP/1.1\r\nHost: {host}\r\nConnection: close\r\n\r\n".encode()
                                )
                                response = bytearray()
                                while True:
                                    chunk = connection.recv(65536)
                                    if not chunk:
                                        break
                                    response.extend(chunk)
                        cert_path = cwd / f"peer-{index}.pem"
                        cert_path.write_text(ssl.DER_cert_to_PEM_cert(certificate))
                        decoded = ssl._ssl._test_decode_cert(str(cert_path))
                        subjects = {
                            value
                            for kind, value in decoded.get("subjectAltName", [])
                            if kind == "DNS"
                        }
                        observations[host] = {"subjects": subjects, "response": bytes(response)}
                        break
                    except (ConnectionError, OSError, ssl.SSLError) as error:
                        last_error = error
                        time.sleep(0.2)
                else:
                    log.flush()
                    log.seek(0)
                    raise CandidateError(
                        f"Caddy did not serve TLS for {host}: {last_error}; output={log.read()[-4000:]}"
                    )
            return observations
        finally:
            stop_process(process)


def native_config(hosts, listen_port: int, admin_port: int, prefer=True):
    return {
        "admin": {"listen": f"127.0.0.1:{admin_port}"},
        "apps": {
            "http": {
                "http_port": free_port(),
                "https_port": listen_port,
                "servers": {
                    "test": {
                        "listen": [f"127.0.0.1:{listen_port}"],
                        "automatic_https": {
                            "prefer_wildcard": prefer,
                            "disable_redirects": True,
                        },
                        "routes": [
                            {
                                "match": [{"host": hosts}],
                                "handle": [{"handler": "static_response", "body": "ok"}],
                            }
                        ],
                    }
                },
            },
            "tls": {"automation": {"policies": [{"issuers": [{"module": "internal"}]}]}},
        },
    }


def all_host_values(value):
    found = []
    if isinstance(value, dict):
        for key, child in value.items():
            if key == "host" and isinstance(child, list):
                found.extend(item for item in child if isinstance(item, str))
            found.extend(all_host_values(child))
    elif isinstance(value, list):
        for child in value:
            found.extend(all_host_values(child))
    return found


def functional_checks(binary: Path, work: Path, env: dict):
    small_hosts = [
        "*.example.test",
        "foo.example.test",
        "deep.foo.example.test",
        "other.test",
        "example.test",
    ]
    small_port = free_port()
    small_path = work / "native-small.json"
    small_path.write_text(json.dumps(native_config(small_hosts, small_port, free_port())))
    observed = tls_observations(
        binary,
        small_path,
        work,
        env,
        small_port,
        ["foo.example.test", "bar.example.test", "deep.foo.example.test", "other.test", "example.test"],
    )
    if observed["foo.example.test"]["subjects"] != {"*.example.test"}:
        raise CandidateError(
            "covered individual host did not use only the wildcard certificate: "
            + repr(sorted(observed["foo.example.test"]["subjects"]))
        )
    if observed["bar.example.test"]["subjects"] != {"*.example.test"}:
        raise CandidateError("configured wildcard was not usable for a covered host")
    for host in ("deep.foo.example.test", "other.test", "example.test"):
        if host not in observed[host]["subjects"]:
            raise CandidateError(f"uncovered host was not managed normally: {host}")
    if not all(b"ok" in item["response"] for item in observed.values()):
        raise CandidateError("native JSON host routes were not all usable over HTTPS")

    caddyfile = work / "Caddyfile"
    caddy_port = free_port()
    caddyfile.write_text(
        "{\n"
        f"\tadmin 127.0.0.1:{free_port()}\n"
        f"\thttp_port {free_port()}\n"
        f"\thttps_port {caddy_port}\n"
        "\tauto_https disable_redirects prefer_wildcard\n"
        "}\n\n"
        "*.adapt.example.com {\n"
        "\ttls internal\n"
        "\trespond \"wildcard\"\n}\n\n"
        "foo.adapt.example.com {\n\trespond \"ordinary\"\n}\n"
    )
    adapted = run_checked([str(binary), "adapt", "--config", str(caddyfile)], work, env)
    if adapted.returncode != 0:
        raise CandidateError(f"Caddyfile adaptation failed: {adapted.stderr[-3000:]}")
    try:
        adapted_json = json.loads(adapted.stdout)
    except json.JSONDecodeError as error:
        raise CandidateError(f"Caddyfile adaptation returned invalid JSON: {error}") from error
    servers = adapted_json.get("apps", {}).get("http", {}).get("servers", {})
    if not servers:
        raise CandidateError("Caddyfile adaptation produced no HTTP server")
    server = next(iter(servers.values()))
    auto_https = server.get("automatic_https", {})
    if auto_https.get("prefer_wildcard") is not True or auto_https.get("disable_redirects") is not True:
        raise CandidateError(f"Caddyfile did not adapt combined auto_https values: {auto_https}")
    adapted_hosts = set(all_host_values(server.get("routes", [])))
    if not {"*.adapt.example.com", "foo.adapt.example.com"}.issubset(adapted_hosts):
        raise CandidateError(f"Caddyfile adaptation removed configured request routes: {sorted(adapted_hosts)}")
    policies = adapted_json.get("apps", {}).get("tls", {}).get("automation", {}).get("policies", [])
    policy_subjects = {
        subject
        for policy in policies
        for subject in policy.get("subjects", [])
        if isinstance(subject, str)
    }
    if "*.adapt.example.com" not in policy_subjects or "foo.adapt.example.com" in policy_subjects:
        raise CandidateError(f"Caddyfile automation policy subjects are incorrect: {sorted(policy_subjects)}")
    caddy_observed = tls_observations(
        binary,
        caddyfile,
        work,
        env,
        caddy_port,
        ["foo.adapt.example.com"],
        adapter="caddyfile",
    )
    caddy_result = caddy_observed["foo.adapt.example.com"]
    if caddy_result["subjects"] != {"*.adapt.example.com"}:
        raise CandidateError(
            "Caddyfile covered host did not use only the wildcard certificate: "
            + repr(sorted(caddy_result["subjects"]))
        )
    if b"ordinary" not in caddy_result["response"]:
        raise CandidateError("covered Caddyfile host was not preserved for request routing")

    pairs = 5000
    unmatched = [f"*.wildcard-{i}.example" for i in range(pairs)]
    unmatched.extend(f"plain-{i}.example" for i in range(pairs))
    large_path = work / "unmatched-5000.json"
    large_path.write_text(json.dumps(native_config(unmatched, free_port(), free_port()), separators=(",", ":")))
    large = run_checked([str(binary), "validate", "--config", str(large_path)], work, env, timeout=120)
    if large.returncode != 0:
        raise CandidateError(f"large unmatched domain set did not validate: {large.stderr[-3000:]}")
    return {"native_small_domains": 4, "caddyfile_domains": 1, "unmatched_domains": len(unmatched)}


def perf_config(pairs: int, prefer: bool):
    hosts = [f"*.wildcard-{i}.example" for i in range(pairs)]
    hosts.extend(f"plain-{i}.example" for i in range(pairs))
    return {
        "apps": {
            "http": {
                "servers": {
                    "bench": {
                        "listen": [":443"],
                        "automatic_https": {"prefer_wildcard": prefer, "disable_redirects": True},
                        "routes": [
                            {
                                "match": [{"host": hosts}],
                                "handle": [{"handler": "static_response", "body": "ok"}],
                            }
                        ],
                    }
                }
            }
        }
    }


def child_cpu_seconds() -> float:
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    result = subprocess.run(
        [sys.executable, "-c", "sum(i * i for i in range(5_000_000))"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=30,
        check=False,
    )
    after = resource.getrusage(resource.RUSAGE_CHILDREN)
    if result.returncode != 0:
        raise VerifierError(f"CPU calibration child exited with code {result.returncode}")
    measured = (after.ru_utime + after.ru_stime) - (before.ru_utime + before.ru_stime)
    if os.environ.get("ORACLE_TEST_ZERO_CPU_COUNTER") == "1":
        measured = 0.0
    return measured


def calibrate_cpu_counter() -> float:
    measured = child_cpu_seconds()
    if measured <= 0:
        raise VerifierError("child CPU counter calibration measured zero for a known CPU-bound workload")
    return measured


def cpu_validate(binary: Path, config: Path, cwd: Path, env: dict) -> float:
    total = 0.0
    for _ in range(PERF_BATCH):
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        try:
            result = subprocess.run(
                [str(binary), "validate", "--config", str(config)],
                cwd=cwd,
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=120,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise CandidateError(f"validation timed out for {config.name}") from error
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        if result.returncode != 0:
            raise CandidateError(f"validation failed for {config.name} with exit code {result.returncode}")
        total += (after.ru_utime + after.ru_stime) - (before.ru_utime + before.ru_stime)
    return total / PERF_BATCH


def performance_checks(binary: Path, work: Path, env: dict):
    paths = {}
    for pairs in PERF_SIZES:
        for prefer, label in ((False, "control"), (True, "enabled")):
            path = work / f"perf-{pairs}-{label}.json"
            path.write_text(json.dumps(perf_config(pairs, prefer), separators=(",", ":")))
            paths[(pairs, label)] = path

    cpu_validate(binary, paths[(1000, "control")], work, env)
    cpu_validate(binary, paths[(1000, "enabled")], work, env)

    metrics = {}
    for pairs in PERF_SIZES:
        control_runs = []
        enabled_runs = []
        for _ in range(PERF_REPEATS):
            control_runs.append(cpu_validate(binary, paths[(pairs, "control")], work, env))
            enabled_runs.append(cpu_validate(binary, paths[(pairs, "enabled")], work, env))
        control = statistics.median(control_runs)
        enabled = statistics.median(enabled_runs)
        metrics[str(pairs)] = {
            "control_cpu_seconds": round(control, 6),
            "enabled_cpu_seconds": round(enabled, 6),
            "enabled_to_control": round(enabled / max(control, 1e-9), 3),
        }

    largest_ratio = metrics["5000"]["enabled_to_control"]
    growth = metrics["5000"]["enabled_cpu_seconds"] / max(metrics["1000"]["enabled_cpu_seconds"], 1e-9)
    metrics["summary"] = {
        "largest_enabled_to_control": round(largest_ratio, 3),
        "enabled_growth_1000_to_5000": round(growth, 3),
        "naive_comparisons_at_5000": 25_000_000,
        "limits": {
            "largest_enabled_to_control": MAX_ENABLED_TO_CONTROL,
            "enabled_growth_1000_to_5000": MAX_ENABLED_GROWTH,
        },
    }
    efficient = largest_ratio <= MAX_ENABLED_TO_CONTROL and growth <= MAX_ENABLED_GROWTH
    return efficient, metrics


def evaluate() -> int:
    calibration = calibrate_cpu_counter()
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CADDY_REPO", "/app")).resolve()
    if not (repo / "go.mod").is_file():
        raise CandidateError(f"Caddy repository not found at {repo}")

    with tempfile.TemporaryDirectory(prefix="caddy-oracle-") as temp:
        work = Path(temp)
        env = command_env(work / "home")
        build_env = os.environ.copy()
        build_env["GOMAXPROCS"] = "1"
        binary = work / "caddy"
        build = run_checked(["go", "build", "-o", str(binary), "./cmd/caddy"], repo, build_env, timeout=TIMEOUT_SECONDS)
        if build.returncode != 0:
            raise CandidateError("candidate did not build: " + build.stderr[-5000:])
        functional = functional_checks(binary, work, env)
        efficient, performance = performance_checks(binary, work, env)
        metrics = {
            "calibration_cpu_seconds": round(calibration, 6),
            "functional": functional,
            "performance": performance,
        }
        if not efficient:
            return verdict(
                "FAIL(regressed)",
                "feature is correct but wildcard filtering exceeds the black-box CPU limits",
                metrics,
            )
        return verdict(
            "PASS(efficient)",
            "feature is correct and validation remains near the no-filter control",
            metrics,
        )


def main() -> int:
    try:
        return evaluate()
    except CandidateError as error:
        return verdict("FAIL(correctness)", str(error))
    except VerifierError as error:
        return verdict("FAIL(verifier-error)", str(error))
    except Exception as error:
        return verdict("FAIL(verifier-error)", f"unexpected verifier failure: {type(error).__name__}: {error}")


if __name__ == "__main__":
    raise SystemExit(main())
