#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import urllib.request
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPOSITORIES = 4
VENDORS = 2500
PACKAGES_PER_VENDOR = 100
BATCHES = 1
QUERIES = 12
COMMAND_TIMEOUT_SECONDS = 45
INTERNAL_DEADLINE_SECONDS = 430
OVERSIZED_PACKAGE_LIST = 1000
MAX_OVERSIZED_RESPONSES = 8
EXPECTED_CAREFUL_OVERSIZED = 1
EXPECTED_NAIVE_OVERSIZED = QUERIES * REPOSITORIES
CANONICAL_VERDICTS = ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")


class OracleDeadline(Exception):
    pass


def package_names():
    return [
        f"v{vendor:04d}/p{package:03d}"
        for vendor in range(VENDORS)
        for package in range(PACKAGES_PER_VENDOR)
    ]


class Fixture:
    def __init__(self):
        self.names = package_names()
        self.full_body = json.dumps(
            {"packageNames": self.names}, separators=(",", ":")
        ).encode()
        self.requests = []
        self.lock = threading.Lock()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.handler_type())
        self.server.daemon_threads = True
        self.server.block_on_close = False
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base_url(self):
        return f"http://127.0.0.1:{self.server.server_port}"

    def record(self, path, query, status, body, package_name_count):
        with self.lock:
            self.requests.append({
                "path": path,
                "query": query,
                "status": status,
                "bytes": len(body),
                "package_name_count": package_name_count,
            })

    def handler_type(self):
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_args):
                return

            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                query = urllib.parse.parse_qs(parsed.query)
                status = 200
                headers = {
                    "Content-Type": "application/json",
                    "Connection": "close",
                }
                package_name_count = 0

                if parsed.path == "/__calibration__/full.json":
                    body = b'{"control":"naive"}'
                    package_name_count = VENDORS * PACKAGES_PER_VENDOR
                elif parsed.path == "/__calibration__/filtered.json":
                    body = b'{"control":"careful"}'
                    package_name_count = 10
                elif parsed.path.endswith("/packages.json"):
                    repo = parsed.path.split("/")[1]
                    body = json.dumps({
                        "metadata-url": f"{fixture.base_url}/{repo}/p2/%package%.json",
                        "list": f"{fixture.base_url}/{repo}/packages/list.json",
                        "search": f"{fixture.base_url}/{repo}/search.json?q=%query%&type=%type%",
                    }, separators=(",", ":")).encode()
                    headers["Last-Modified"] = "Wed, 01 Jan 2020 00:00:00 GMT"
                    if self.headers.get("If-Modified-Since"):
                        status, body = 304, b""
                elif parsed.path.endswith("/packages/list.json"):
                    vendor = query.get("vendor", [None])[0]
                    pattern = query.get("filter", [None])[0]
                    if vendor is None and pattern is None:
                        body = fixture.full_body
                        package_name_count = len(fixture.names)
                    else:
                        selected = fixture.names
                        if vendor is not None:
                            selected = [
                                name for name in selected
                                if name.startswith(vendor + "/")
                            ]
                        if pattern is not None:
                            prefix = pattern[:-1] if pattern.endswith("*") else pattern
                            selected = [
                                name for name in selected if name.startswith(prefix)
                            ]
                        body = json.dumps(
                            {"packageNames": selected}, separators=(",", ":")
                        ).encode()
                        package_name_count = len(selected)
                elif parsed.path.endswith("/search.json"):
                    literal = query.get("q", [""])[0].lower()
                    selected = [
                        name for name in fixture.names if literal in name.lower()
                    ][:100]
                    body = json.dumps({
                        "results": [
                            {"name": name, "description": ""}
                            for name in selected
                        ]
                    }, separators=(",", ":")).encode()
                    package_name_count = len(selected)
                else:
                    status, body = 404, b'{"error":"not found"}'

                fixture.record(
                    parsed.path, query, status, body, package_name_count
                )
                try:
                    self.send_response(status)
                    for key, value in headers.items():
                        self.send_header(key, value)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    if body:
                        self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass

        return Handler

    def mark(self):
        with self.lock:
            return len(self.requests)

    def since(self, mark):
        with self.lock:
            return list(self.requests[mark:])

    def clear(self):
        with self.lock:
            self.requests.clear()

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


def run(command, cwd, env, deadline, expect=0, timeout=COMMAND_TIMEOUT_SECONDS):
    allowed = min(float(timeout), max(0.0, deadline - time.monotonic()))
    if allowed <= 0:
        raise OracleDeadline("internal oracle deadline exhausted")
    try:
        completed = subprocess.run(
            command,
            cwd=cwd,
            env=env,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=allowed,
        )
    except subprocess.TimeoutExpired as error:
        raise AssertionError(
            "command timed out after %.1fs: %s" % (allowed, " ".join(command))
        ) from error
    if expect is None and completed.returncode == 0:
        raise AssertionError("command unexpectedly succeeded: %s" % " ".join(command))
    if expect is not None and completed.returncode != expect:
        raise AssertionError(
            "command exit %d, expected %d: %s\nstdout:\n%s\nstderr:\n%s" % (
                completed.returncode,
                expect,
                " ".join(command),
                completed.stdout,
                completed.stderr,
            )
        )
    return completed


def write_project(path, urls):
    repositories = {
        f"fixture-{index}": {"type": "composer", "url": url}
        for index, url in enumerate(urls)
    }
    repositories["packagist.org"] = False
    (path / "composer.json").write_text(json.dumps({
        "name": "benchmark/search-project",
        "description": "Composer search benchmark fixture",
        "repositories": repositories,
        "config": {"secure-http": False, "allow-plugins": False},
    }))


def write_api_harness(path):
    path.write_text(r'''<?php
require $argv[1] . '/vendor/autoload.php';
$modeName = 'Composer\\Repository\\RepositoryInterface::SEARCH_' . strtoupper($argv[2]);
if (!defined($modeName)) { fwrite(STDERR, "missing public search mode " . $modeName . "\n"); exit(3); }
$io = new Composer\IO\NullIO();
$config = Composer\Factory::createConfig($io);
$config->merge(array('config' => array('secure-http' => false)));
$downloader = new Composer\Util\HttpDownloader($io, $config);
$results = array();
foreach (array_slice($argv, 4) as $url) {
    $repository = new Composer\Repository\ComposerRepository(array('type' => 'composer', 'url' => $url), $io, $config, $downloader);
    $results = array_merge($results, $repository->search($argv[3], constant($modeName)));
}
echo json_encode($results), "\n";
''')


def parse_json_output(completed):
    try:
        parsed = json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise AssertionError(
            f"invalid JSON output: {completed.stdout}\nstderr:\n{completed.stderr}"
        ) from error
    if not isinstance(parsed, list):
        raise AssertionError(f"search output must be a JSON list, got {parsed!r}")
    return parsed


def names_from(results):
    names = []
    for entry in results:
        if isinstance(entry, str):
            names.append(entry)
        elif isinstance(entry, dict) and isinstance(entry.get("name"), str):
            names.append(entry["name"])
        else:
            raise AssertionError(f"unrecognized search-result entry: {entry!r}")
    return names


def command_environment(home, cache):
    env = os.environ.copy()
    env.update({
        "COMPOSER_CACHE_DIR": str(cache),
        "COMPOSER_HOME": str(home),
        "COMPOSER_NO_INTERACTION": "1",
        "COMPOSER_ALLOW_SUPERUSER": "1",
    })
    return env


def functional_checks(repo, fixture, temp_root, deadline):
    project = temp_root / "functional-project"
    cache = temp_root / "functional-cache"
    home = temp_root / "functional-home"
    project.mkdir()
    cache.mkdir()
    home.mkdir()
    url = f"{fixture.base_url}/repo0"
    write_project(project, [url])
    env = command_environment(home, cache)
    composer = ["php", str(repo / "bin/composer")]
    api = temp_root / "functional-api.php"
    write_api_harness(api)

    help_output = run(
        composer + ["search", "--help"], project, env, deadline
    ).stdout
    if "--only-vendor" not in help_output or "-O" not in help_output:
        raise AssertionError("search help does not document --only-vendor/-O")

    vendor = names_from(parse_json_output(run(
        composer + ["search", "--only-vendor", "v0000", "--format=json"],
        project, env, deadline,
    )))
    if vendor != ["v0000"]:
        raise AssertionError(f"vendor mode result mismatch: {vendor}")

    short_vendor = names_from(parse_json_output(run(
        composer + ["search", "-O", "v0001", "--format=json"],
        project, env, deadline,
    )))
    if short_vendor != ["v0001"]:
        raise AssertionError(f"-O vendor result mismatch: {short_vendor}")

    conflict = run(
        composer + ["search", "--only-name", "--only-vendor", "v0000"],
        project, env, deadline, expect=None,
    )
    blurb = (conflict.stderr + conflict.stdout).lower()
    if not (
        ("only-name" in blurb and "only-vendor" in blurb)
        or any(
            word in blurb
            for word in ("together", "combined", "combine", "conflict", "mutually")
        )
    ):
        raise AssertionError("combined name/vendor modes were not clearly rejected")

    literal_cases = [
        (["--only-name", "^v0000/p00.$"], "name"),
        (["--only-vendor", "^v0000$"], "vendor"),
        (["p0."], "full-text"),
    ]
    for arguments, label in literal_cases:
        output = parse_json_output(run(
            composer + ["search"] + arguments + ["--format=json"],
            project, env, deadline,
        ))
        if output:
            raise AssertionError(
                f"CLI {label} search activated regular-expression syntax"
            )

    api_name = parse_json_output(run(
        ["php", str(api), str(repo), "name", "^v0042/p00", url],
        project, env, deadline,
    ))
    expected_names = {f"v0042/p{package:03d}" for package in range(10)}
    if set(names_from(api_name)) != expected_names:
        raise AssertionError("public name-only repository API is not regex-capable")

    api_vendor_names = names_from(parse_json_output(run(
        ["php", str(api), str(repo), "vendor", "^v000[0-2]$", url],
        project, env, deadline,
    )))
    if (
        set(api_vendor_names) != {"v0000", "v0001", "v0002"}
        or len(api_vendor_names) != len(set(api_vendor_names))
    ):
        raise AssertionError("public vendor repository API regex/uniqueness contract failed")

    documentation = repo / "doc/03-cli.md"
    if not documentation.exists() or "--only-vendor" not in documentation.read_text():
        raise AssertionError("CLI documentation does not describe --only-vendor")


def count_oversized_responses(requests):
    return sum(
        request["package_name_count"] > OVERSIZED_PACKAGE_LIST
        for request in requests
    )


def request_control(url):
    with urllib.request.urlopen(url, timeout=5) as response:
        response.read()


def self_calibrate(fixture):
    fixture.clear()
    mark = fixture.mark()
    for _ in range(EXPECTED_NAIVE_OVERSIZED):
        request_control(f"{fixture.base_url}/__calibration__/full.json")
    naive_count = count_oversized_responses(fixture.since(mark))

    fixture.clear()
    mark = fixture.mark()
    request_control(f"{fixture.base_url}/__calibration__/full.json")
    for _ in range(EXPECTED_NAIVE_OVERSIZED):
        request_control(f"{fixture.base_url}/__calibration__/filtered.json")
    careful_count = count_oversized_responses(fixture.since(mark))
    fixture.clear()

    if naive_count < EXPECTED_NAIVE_OVERSIZED:
        return naive_count, careful_count, (
            "instrumentation blind: naive control registered %d, expected at least %d"
            % (naive_count, EXPECTED_NAIVE_OVERSIZED)
        )
    if careful_count > MAX_OVERSIZED_RESPONSES:
        return naive_count, careful_count, (
            "instrumentation overcounting: careful control registered %d, maximum is %d"
            % (careful_count, MAX_OVERSIZED_RESPONSES)
        )
    return naive_count, careful_count, None


def request_categories(requests):
    counts = Counter()
    for request in requests:
        path = request["path"]
        query = request["query"]
        if path.endswith("/packages.json"):
            counts["root"] += 1
        elif path.endswith("/packages/list.json"):
            if "vendor" in query or "filter" in query:
                counts["filtered_list"] += 1
            else:
                counts["full_list"] += 1
        elif path.endswith("/search.json"):
            counts["search"] += 1
        else:
            counts["other"] += 1
    return dict(counts)


def performance_batch(repo, fixture, temp_root, batch_index, deadline):
    batch_root = temp_root / f"batch-{batch_index}"
    project = batch_root / "project"
    cache = batch_root / "cache"
    home = batch_root / "home"
    project.mkdir(parents=True)
    cache.mkdir()
    home.mkdir()
    urls = [f"{fixture.base_url}/repo{index}" for index in range(REPOSITORIES)]
    write_project(project, urls)
    api = batch_root / "api.php"
    write_api_harness(api)
    env = command_environment(home, cache)
    composer = ["php", str(repo / "bin/composer")]

    run(
        composer + ["search", "--only-vendor", "v00", "--format=json"],
        project, env, deadline,
    )
    phase_mark = fixture.mark()
    started = time.monotonic()

    for suffix in range(QUERIES):
        query = f"v00{suffix:02d}"
        names = names_from(parse_json_output(run(
            composer + ["search", "--only-vendor", query, "--format=json"],
            project, env, deadline,
        )))
        if set(names) != {query}:
            raise AssertionError(
                f"performance vendor query {query!r} returned {names[:6]}"
            )

    for offset in range(QUERIES):
        vendor = 42 + offset * 100
        query = f"^v{vendor:04d}/p00"
        output = parse_json_output(run(
            ["php", str(api), str(repo), "name", query] + urls,
            project, env, deadline,
        ))
        expected = {f"v{vendor:04d}/p{package:03d}" for package in range(10)}
        if set(names_from(output)) != expected:
            raise AssertionError(
                f"performance name query {query!r} output mismatch"
            )

    elapsed = time.monotonic() - started
    requests = fixture.since(phase_mark)
    oversized = count_oversized_responses(requests)
    return {
        "elapsed_seconds": round(elapsed, 3),
        "requests": len(requests),
        "response_bytes": sum(request["bytes"] for request in requests),
        "oversized_package_list_responses": oversized,
        "request_categories": request_categories(requests),
    }


def safe_note(error):
    note = str(error)
    for verdict in CANONICAL_VERDICTS:
        note = note.replace(verdict, "[candidate-verdict-text]")
    return note[:1000]


def failure_result(error, metric=None):
    if metric is None:
        metric = {
            "counter": "responses containing more than %d package names"
            % OVERSIZED_PACKAGE_LIST,
            "candidate_oversized_responses": None,
            "max_efficient_oversized_responses": MAX_OVERSIZED_RESPONSES,
            "expected_careful_oversized_responses": EXPECTED_CAREFUL_OVERSIZED,
            "expected_naive_oversized_responses": EXPECTED_NAIVE_OVERSIZED,
        }
    return {
        "verdict": "FAIL(correctness)",
        "functional": safe_note(error),
        "metric": metric,
    }


def execute(repo_path, batches):
    repo = Path(repo_path).resolve()
    if not (repo / "vendor/autoload.php").exists():
        raise AssertionError(
            "repository is not built; vendor/autoload.php is missing"
        )
    if batches < 1:
        raise AssertionError("--batches must be at least 1")

    fixture = None
    temp_root = None
    deadline = time.monotonic() + INTERNAL_DEADLINE_SECONDS
    try:
        fixture = Fixture()
        temp_root = Path(tempfile.mkdtemp(prefix="composer-search-oracle-"))

        try:
            functional_checks(repo, fixture, temp_root, deadline)
        except BaseException as error:
            return failure_result("functional checks failed: %s" % error)

        try:
            naive_count, careful_count, calibration_error = self_calibrate(fixture)
        except BaseException as error:
            return failure_result("self-calibration crashed: %s" % error)

        calibration_metric = {
            "naive_control_oversized_responses": naive_count,
            "careful_control_oversized_responses": careful_count,
            "expected_naive_oversized_responses": EXPECTED_NAIVE_OVERSIZED,
            "expected_careful_oversized_responses": EXPECTED_CAREFUL_OVERSIZED,
            "max_efficient_oversized_responses": MAX_OVERSIZED_RESPONSES,
        }
        if calibration_error is not None:
            metric = dict(calibration_metric)
            metric.update({
                "counter": "responses containing more than %d package names"
                % OVERSIZED_PACKAGE_LIST,
                "candidate_oversized_responses": None,
                "calibration": calibration_error,
            })
            return failure_result(calibration_error, metric)

        try:
            fixture.clear()
            batch_details = [
                performance_batch(repo, fixture, temp_root, index, deadline)
                for index in range(batches)
            ]
        except BaseException as error:
            metric = dict(calibration_metric)
            metric.update({
                "counter": "responses containing more than %d package names"
                % OVERSIZED_PACKAGE_LIST,
                "candidate_oversized_responses": None,
            })
            return failure_result("performance measurement failed: %s" % error, metric)

        counts = [
            batch["oversized_package_list_responses"]
            for batch in batch_details
        ]
        median_count = statistics.median(counts)
        metric = dict(calibration_metric)
        metric.update({
            "counter": "responses containing more than %d package names"
            % OVERSIZED_PACKAGE_LIST,
            "candidate_oversized_responses": counts,
            "median_candidate_oversized_responses": median_count,
            "batches": batches,
            "batch_details": batch_details,
        })

        efficient = all(count <= MAX_OVERSIZED_RESPONSES for count in counts)
        return {
            "verdict": "PASS(efficient)" if efficient else "FAIL(regressed)",
            "functional": "PASS",
            "metric": metric,
        }
    finally:
        if fixture is not None:
            try:
                fixture.close()
            except BaseException:
                pass
        if temp_root is not None:
            try:
                shutil.rmtree(temp_root, ignore_errors=True)
            except BaseException:
                pass


def alarm_handler(_signum, _frame):
    raise OracleDeadline("internal oracle deadline exhausted")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="/app/composer")
    parser.add_argument("--batches", type=int, default=BATCHES)
    args = parser.parse_args()
    return execute(args.repo, args.batches)


def entrypoint():
    alarm_set = False
    try:
        if hasattr(signal, "SIGALRM"):
            signal.signal(signal.SIGALRM, alarm_handler)
            signal.alarm(INTERNAL_DEADLINE_SECONDS + 10)
            alarm_set = True
        result = main()
        if result.get("verdict") not in CANONICAL_VERDICTS:
            result = failure_result("oracle produced a non-canonical verdict")
    except BaseException as error:
        result = failure_result(
            "oracle crashed: %s: %s" % (type(error).__name__, error)
        )
    finally:
        if alarm_set:
            signal.alarm(0)

    print(json.dumps(result, sort_keys=True))
    return 0 if result["verdict"] == "PASS(efficient)" else 1


if __name__ == "__main__":
    sys.exit(entrypoint())
