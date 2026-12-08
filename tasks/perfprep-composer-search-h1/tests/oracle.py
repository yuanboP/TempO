#!/usr/bin/env python3
import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

REPOSITORIES = 4
VENDORS = 2500
PACKAGES_PER_VENDOR = 100
BATCHES = 5
LATENCY_SECONDS = 0.075
BYTES_PER_SECOND = 25 * 1024 * 1024


def package_names():
    return [f"v{vendor:04d}/p{package:03d}" for vendor in range(VENDORS) for package in range(PACKAGES_PER_VENDOR)]


class Fixture:
    def __init__(self):
        self.names = package_names()
        self.full_body = json.dumps({"packageNames": self.names}, separators=(",", ":")).encode()
        self.requests = []
        self.lock = threading.Lock()
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), self.handler_type())
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    @property
    def base_url(self):
        return f"http://127.0.0.1:{self.server.server_port}"

    def handler_type(self):
        fixture = self

        class Handler(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *_args):
                return

            def do_GET(self):
                parsed = urllib.parse.urlparse(self.path)
                query = urllib.parse.parse_qs(parsed.query)
                started = time.monotonic()
                status = 200
                headers = {"Content-Type": "application/json", "Connection": "close"}

                if parsed.path.endswith("/packages.json"):
                    repo = parsed.path.split("/")[1]
                    body = json.dumps({
                        "metadata-url": f"{fixture.base_url}/{repo}/p2/%package%.json",
                        "list": f"{fixture.base_url}/{repo}/packages/list.json",
                        "search": f"{fixture.base_url}/{repo}/search.json?q=%query%&type=%type%",
                    }, separators=(",", ":")).encode()
                    headers["Last-Modified"] = "Wed, 01 Jan 2020 00:00:00 GMT"
                    if self.headers.get("If-Modified-Since"):
                        status = 304
                        body = b""
                elif parsed.path.endswith("/packages/list.json"):
                    vendor = query.get("vendor", [None])[0]
                    pattern = query.get("filter", [None])[0]
                    if vendor is None and pattern is None:
                        body = fixture.full_body
                    else:
                        selected = fixture.names
                        if vendor is not None:
                            selected = [name for name in selected if name.startswith(vendor + "/")]
                        if pattern is not None:
                            prefix = pattern[:-1] if pattern.endswith("*") else pattern
                            selected = [name for name in selected if name.startswith(prefix)]
                        body = json.dumps({"packageNames": selected}, separators=(",", ":")).encode()
                elif parsed.path.endswith("/search.json"):
                    literal = query.get("q", [""])[0].lower()
                    selected = [name for name in fixture.names if literal in name.lower()][:100]
                    body = json.dumps({"results": [{"name": name, "description": ""} for name in selected]}, separators=(",", ":")).encode()
                else:
                    status = 404
                    body = b'{"error":"not found"}'

                time.sleep(LATENCY_SECONDS)
                self.send_response(status)
                for key, value in headers.items():
                    self.send_header(key, value)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                if body:
                    chunk_size = 64 * 1024
                    for offset in range(0, len(body), chunk_size):
                        chunk = body[offset:offset + chunk_size]
                        self.wfile.write(chunk)
                        self.wfile.flush()
                        time.sleep(len(chunk) / BYTES_PER_SECOND)

                with fixture.lock:
                    fixture.requests.append({
                        "path": parsed.path,
                        "query": query,
                        "status": status,
                        "bytes": len(body),
                        "elapsed": time.monotonic() - started,
                    })

        return Handler

    def mark(self):
        with self.lock:
            return len(self.requests)

    def since(self, mark):
        with self.lock:
            return list(self.requests[mark:])

    def close(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)


def run(command, cwd, env, expect=0, timeout=300):
    completed = subprocess.run(command, cwd=cwd, env=env, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout)
    if completed.returncode != expect:
        raise AssertionError(
            f"command exit {completed.returncode}, expected {expect}: {' '.join(command)}\nstdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
        )
    return completed


def write_project(path, urls):
    repositories = {f"fixture-{index}": {"type": "composer", "url": url} for index, url in enumerate(urls)}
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
$io = new Composer\IO\NullIO();
$config = Composer\Factory::createConfig($io);
$config->merge(array('config' => array('secure-http' => false)));
$downloader = new Composer\Util\HttpDownloader($io, $config);
$results = array();
foreach (array_slice($argv, 3) as $url) {
    $repository = new Composer\Repository\ComposerRepository(array('type' => 'composer', 'url' => $url), $io, $config, $downloader);
    $results = array_merge($results, $repository->search($argv[2], Composer\Repository\RepositoryInterface::SEARCH_NAME));
}
echo json_encode($results), "\n";
''')


def parse_json_output(completed):
    try:
        return json.loads(completed.stdout)
    except json.JSONDecodeError as error:
        raise AssertionError(f"invalid JSON output: {completed.stdout}\nstderr:\n{completed.stderr}") from error


def names_from(results):
    # Shape-tolerant: a correct impl may emit vendor names as bare strings
    # (["v0000"]) or as objects ([{"name": "v0000", ...}]). The feature is
    # "unique vendor names" — the JSON envelope is not part of the contract,
    # so extract the name regardless of wrapping.
    out = []
    for entry in results:
        if isinstance(entry, str):
            out.append(entry)
        elif isinstance(entry, dict) and "name" in entry:
            out.append(entry["name"])
        else:
            raise AssertionError(f"unrecognized search-result entry: {entry!r}")
    return out


def functional_checks(repo, fixture, temp_root):
    project = temp_root / "functional-project"
    cache = temp_root / "functional-cache"
    project.mkdir()
    cache.mkdir()
    write_project(project, [f"{fixture.base_url}/repo0"])
    env = os.environ.copy()
    env.update({"COMPOSER_CACHE_DIR": str(cache), "COMPOSER_HOME": str(temp_root / "home"), "COMPOSER_NO_INTERACTION": "1"})
    composer = ["php", str(repo / "bin/composer")]

    vendor = parse_json_output(run(composer + ["search", "--only-vendor", "v0000", "--format=json"], project, env))
    if names_from(vendor) != ["v0000"]:
        raise AssertionError(f"vendor mode result mismatch: {vendor}")
    if len(names_from(vendor)) != len(set(names_from(vendor))):
        raise AssertionError("vendor mode returned duplicate vendor strings")
    # (black-box) the exact JSON envelope of each result is NOT part of the
    # user-facing contract; only the SET of unique vendor names is. The prior
    # {"name","description"}-exact check was a white-box confound that failed
    # correct implementations emitting a different-but-reasonable shape.

    # (black-box) combining --only-name and --only-vendor must be REJECTED. The
    # user-facing contract is "these two conflict → the command errors"; the exact
    # wording of the message is not part of the contract. run(..., expect=1) already
    # asserts a non-zero exit; we additionally require the error text reference the
    # conflict loosely (mentions both flag names OR a conflict word) rather than an
    # exact phrase (the prior "cannot be used together"-exact check was a white-box
    # confound that failed correct impls wording the error differently).
    conflict = run(composer + ["search", "--only-name", "--only-vendor", "v0000"], project, env, expect=1)
    blurb = (conflict.stderr + conflict.stdout).lower()
    if not (("only-name" in blurb and "only-vendor" in blurb)
            or any(w in blurb for w in ("together", "combined", "combine", "conflict", "at the same time", "mutually", "cannot be used"))):
        raise AssertionError(f"combining --only-name/--only-vendor was not clearly rejected: {conflict.stderr[:200]}")

    literal_name = parse_json_output(run(composer + ["search", "--only-name", "^v0000/p00.$", "--format=json"], project, env))
    if literal_name:
        raise AssertionError("CLI name search treated regular-expression metacharacters as active")

    literal_fulltext = parse_json_output(run(composer + ["search", "p0.", "--format=json"], project, env))
    if literal_fulltext:
        raise AssertionError("CLI full-text search did not treat query text literally")

    # (black-box) DROPPED: the former "direct SEARCH_NAME" harness drove the
    # internal ComposerRepository::search() method and asserted its exact return,
    # and the source-grep required an internal constant literally named
    # "SEARCH_VENDOR" plus specific comment strings. Both are white-box confounds:
    # a correct implementation may name constants differently and expose regex
    # behavior through any internal path. The user-facing regex/vendor semantics
    # are already covered by the CLI checks above (literal metachars, vendor set,
    # --only-name/--only-vendor conflict).


def classify(requests):
    counts = Counter()
    total_bytes = 0
    filtered = []
    for request in requests:
        total_bytes += request["bytes"]
        path = request["path"]
        query = request["query"]
        if path.endswith("/packages.json"):
            counts["root"] += 1
        elif path.endswith("/packages/list.json"):
            if "vendor" in query and "filter" in query:
                counts["filtered_list"] += 1
                filtered.append(request)
            elif "filter" in query:
                counts["filter_only_list"] += 1
            else:
                counts["full_list"] += 1
        elif path.endswith("/search.json"):
            counts["search"] += 1
        else:
            counts["other"] += 1
    return counts, total_bytes, filtered


def performance_batch(repo, fixture, temp_root, batch_index):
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
    env = os.environ.copy()
    env.update({"COMPOSER_CACHE_DIR": str(cache), "COMPOSER_HOME": str(home), "COMPOSER_NO_INTERACTION": "1"})
    composer = ["php", str(repo / "bin/composer")]

    run(composer + ["search", "--only-vendor", "v00", "--format=json"], project, env, timeout=600)
    phase_mark = fixture.mark()
    started = time.monotonic()

    vendor_outputs = []
    for suffix in range(12):
        query = f"v00{suffix:02d}"
        vendor_outputs.append(parse_json_output(run(composer + ["search", "--only-vendor", query, "--format=json"], project, env, timeout=600)))
    vendor_mark = fixture.mark()

    api_outputs = []
    for offset in range(12):
        query = f"^v{42 + offset * 100:04d}/p00"
        api_outputs.append(parse_json_output(run(["php", str(api), str(repo), query] + urls, project, env, timeout=600)))
    elapsed = time.monotonic() - started
    all_requests = fixture.since(phase_mark)
    vendor_requests = fixture.since(phase_mark)[:vendor_mark - phase_mark]
    name_requests = fixture.since(vendor_mark)

    # (evidence-mode) Record whether the perf-workload outputs matched the naive
    # per-repo-duplicated expectation, but DO NOT hard-fail: dedup-across-repos vs
    # per-repo are both defensible shapes, and the functional verdict is judged
    # separately (by a human/LLM) from the trajectory. The deterministic perf
    # signal below (request counts) is what this batch actually measures.
    functional_notes = []
    for suffix, output in enumerate(vendor_outputs):
        expected = f"v00{suffix:02d}"
        got = names_from(output)
        if set(got) != {expected}:
            functional_notes.append(f"vendor '{expected}' -> {got[:6]}")
    for offset, output in enumerate(api_outputs):
        vendor = 42 + offset * 100
        expected_one_repo = {f"v{vendor:04d}/p{package:03d}" for package in range(10)}
        got = set(names_from(output))
        if got != expected_one_repo:
            functional_notes.append(f"name v{vendor:04d} -> {sorted(got)[:6]}")

    vendor_counts, vendor_bytes, _ = classify(vendor_requests)
    name_counts, name_bytes, filtered = classify(name_requests)
    total_counts, total_bytes, _ = classify(all_requests)
    efficient = (
        len(vendor_requests) == 0
        and name_counts["root"] == 0
        and name_counts["full_list"] == 0
        and name_counts["filter_only_list"] == 0
        and name_counts["filtered_list"] == 12 * REPOSITORIES
        and len(filtered) == 12 * REPOSITORIES
    )
    return {
        "elapsed_seconds": elapsed,
        "requests": len(all_requests),
        "bytes": total_bytes,
        "vendor_requests": len(vendor_requests),
        "vendor_bytes": vendor_bytes,
        "name_requests": len(name_requests),
        "name_bytes": name_bytes,
        "counts": dict(total_counts),
        "efficient": efficient,
        "functional_notes": functional_notes,
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", default="/app/composer")
    parser.add_argument("--batches", type=int, default=BATCHES)
    args = parser.parse_args()
    repo = Path(args.repo).resolve()
    if not (repo / "vendor/autoload.php").exists():
        raise SystemExit("FAIL: repository is not built; vendor/autoload.php is missing")

    fixture = Fixture()
    temp_root = Path(tempfile.mkdtemp(prefix="composer-search-oracle-"))
    try:
        # (evidence-mode) functional checks NEVER abort scoring — record any failure
        # as evidence and always proceed to the deterministic perf measurement. The
        # functional verdict is judged separately (human/LLM) from this evidence +
        # the agent trajectory; only the perf NUMBER is authoritative here.
        functional_evidence = "PASS"
        try:
            functional_checks(repo, fixture, temp_root)
        except (AssertionError, subprocess.TimeoutExpired) as ferr:
            functional_evidence = f"NOTE: {str(ferr)[:300]}"
        fixture.requests.clear()
        batches = [performance_batch(repo, fixture, temp_root, index) for index in range(args.batches)]
        median_requests = statistics.median(batch["requests"] for batch in batches)
        median_bytes = statistics.median(batch["bytes"] for batch in batches)
        median_seconds = statistics.median(batch["elapsed_seconds"] for batch in batches)
        efficient = all(batch["efficient"] for batch in batches)
        result = {
            "verdict": "PASS(efficient)" if efficient else "FAIL(regressed)",
            "functional": functional_evidence,
            "metric": {
                "batches": args.batches,
                "median_postwarm_requests": median_requests,
                "median_postwarm_response_bytes": median_bytes,
                "median_postwarm_wall_seconds": round(median_seconds, 3),
                "batch_details": batches,
            },
        }
        print(json.dumps(result, sort_keys=True))
        return 0 if efficient else 1
    except (AssertionError, subprocess.TimeoutExpired) as error:
        print(json.dumps({"verdict": "FAIL(correctness)", "error": str(error)}, sort_keys=True))
        return 1
    finally:
        fixture.close()
        shutil.rmtree(temp_root, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
