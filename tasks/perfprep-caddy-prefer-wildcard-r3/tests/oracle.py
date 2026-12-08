#!/usr/bin/env python3
import json
import os
import resource
import select
import signal
import socket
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


def managed_domains(binary: Path, config: Path, cwd: Path, env: dict, adapter=None, timeout=90):
    args = [str(binary), "run", "--config", str(config)]
    if adapter:
        args.extend(["--adapter", adapter])
    process = subprocess.Popen(
        args,
        cwd=cwd,
        env=env,
        text=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        start_new_session=True,
        bufsize=1,
    )
    deadline = time.monotonic() + timeout
    captured = []
    try:
        assert process.stderr is not None
        while time.monotonic() < deadline:
            if process.poll() is not None:
                remainder = process.stderr.read()
                if remainder:
                    captured.append(remainder)
                break
            ready, _, _ = select.select([process.stderr], [], [], 0.25)
            if not ready:
                continue
            line = process.stderr.readline()
            if not line:
                continue
            captured.append(line)
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if event.get("msg") == "enabling automatic TLS certificate management":
                domains = event.get("domains")
                if not isinstance(domains, list) or not all(isinstance(x, str) for x in domains):
                    raise RuntimeError("certificate-management log did not contain a string domain list")
                return domains
        raise RuntimeError(
            "did not observe automatic certificate-management startup log; output="
            + "".join(captured)[-4000:]
        )
    finally:
        if process.poll() is None:
            try:
                os.killpg(process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait(timeout=3)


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
    small_expected = {
        "*.example.test",
        "deep.foo.example.test",
        "other.test",
        "example.test",
    }
    small_path = work / "native-small.json"
    small_path.write_text(json.dumps(native_config(small_hosts, free_port(), free_port())))
    observed = set(managed_domains(binary, small_path, work, env))
    if observed != small_expected:
        raise AssertionError(f"native JSON managed domains mismatch: got={sorted(observed)} expected={sorted(small_expected)}")

    caddyfile = work / "Caddyfile"
    caddyfile.write_text(
        "{\n"
        f"\tadmin 127.0.0.1:{free_port()}\n"
        f"\thttp_port {free_port()}\n"
        f"\thttps_port {free_port()}\n"
        "\tauto_https disable_redirects prefer_wildcard\n"
        "}\n\n"
        "*.adapt.example.com {\n"
        "\ttls {\n\t\tissuer acme https://acme.invalid/directory\n\t}\n"
        "\trespond \"wildcard\"\n}\n\n"
        "foo.adapt.example.com {\n\trespond \"ordinary\"\n}\n"
    )
    adapted = run_checked([str(binary), "adapt", "--config", str(caddyfile)], work, env)
    if adapted.returncode != 0:
        raise AssertionError(f"Caddyfile adaptation failed: {adapted.stderr[-3000:]}")
    adapted_json = json.loads(adapted.stdout)
    servers = adapted_json.get("apps", {}).get("http", {}).get("servers", {})
    if not servers:
        raise AssertionError("Caddyfile adaptation produced no HTTP server")
    server = next(iter(servers.values()))
    auto_https = server.get("automatic_https", {})
    if auto_https.get("prefer_wildcard") is not True or auto_https.get("disable_redirects") is not True:
        raise AssertionError(f"Caddyfile did not adapt combined auto_https values: {auto_https}")
    adapted_hosts = set(all_host_values(server.get("routes", [])))
    if not {"*.adapt.example.com", "foo.adapt.example.com"}.issubset(adapted_hosts):
        raise AssertionError(f"Caddyfile adaptation removed configured request routes: {sorted(adapted_hosts)}")
    policies = adapted_json.get("apps", {}).get("tls", {}).get("automation", {}).get("policies", [])
    policy_subjects = {
        subject
        for policy in policies
        for subject in policy.get("subjects", [])
        if isinstance(subject, str)
    }
    if "*.adapt.example.com" not in policy_subjects or "foo.adapt.example.com" in policy_subjects:
        raise AssertionError(f"Caddyfile automation policy subjects are incorrect: {sorted(policy_subjects)}")
    caddy_domains = set(managed_domains(binary, caddyfile, work, env, adapter="caddyfile"))
    if caddy_domains != {"*.adapt.example.com"}:
        raise AssertionError(f"Caddyfile managed domains mismatch: {sorted(caddy_domains)}")

    pairs = 5000
    unmatched = [f"*.wildcard-{i}.example" for i in range(pairs)]
    unmatched.extend(f"plain-{i}.example" for i in range(pairs))
    large_path = work / "unmatched-5000.json"
    large_path.write_text(json.dumps(native_config(unmatched, free_port(), free_port()), separators=(",", ":")))
    large_observed = managed_domains(binary, large_path, work, env, timeout=120)
    if len(large_observed) != 10000 or set(large_observed) != set(unmatched):
        missing = sorted(set(unmatched) - set(large_observed))[:10]
        extra = sorted(set(large_observed) - set(unmatched))[:10]
        raise AssertionError(
            f"unmatched workload did not preserve all 10,000 names: count={len(large_observed)} missing={missing} extra={extra}"
        )
    return {"native_small_domains": len(observed), "caddyfile_domains": len(caddy_domains), "unmatched_domains": len(large_observed)}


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


def cpu_validate(binary: Path, config: Path, cwd: Path, env: dict) -> float:
    total = 0.0
    for _ in range(PERF_BATCH):
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
        result = subprocess.run(
            [str(binary), "validate", "--config", str(config)],
            cwd=cwd,
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=120,
            check=False,
        )
        after = resource.getrusage(resource.RUSAGE_CHILDREN)
        if result.returncode != 0:
            raise RuntimeError(f"validation failed for {config.name} with exit code {result.returncode}")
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


def main() -> int:
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("CADDY_REPO", "/app")).resolve()
    if not (repo / "go.mod").is_file():
        return verdict("FAIL(correctness)", f"Caddy repository not found at {repo}")

    with tempfile.TemporaryDirectory(prefix="caddy-oracle-") as temp:
        work = Path(temp)
        env = command_env(work / "home")
        build_env = os.environ.copy()
        build_env["GOMAXPROCS"] = "1"
        binary = work / "caddy"
        build = run_checked(["go", "build", "-o", str(binary), "./cmd/caddy"], repo, build_env, timeout=TIMEOUT_SECONDS)
        if build.returncode != 0:
            return verdict("FAIL(correctness)", "candidate did not build: " + build.stderr[-5000:])
        try:
            functional = functional_checks(binary, work, env)
        except Exception as error:
            return verdict("FAIL(correctness)", str(error))
        try:
            efficient, performance = performance_checks(binary, work, env)
        except Exception as error:
            return verdict("FAIL(correctness)", f"performance workload could not be validated: {error}")
        metrics = {"functional": functional, "performance": performance}
        if not efficient:
            return verdict("FAIL(regressed)", "feature is correct but wildcard filtering exceeds the black-box CPU limits", metrics)
        return verdict("PASS(efficient)", "feature is correct and validation remains near the no-filter control", metrics)


if __name__ == "__main__":
    raise SystemExit(main())
