#!/usr/bin/env python3
import email.utils
import http.client
import os
import pathlib
import signal
import struct
import subprocess
import sys
import tempfile
import time

PASS = "PASS(efficient)"
FAIL_REGRESSED = "FAIL(regressed)"
FAIL_CORRECTNESS = "FAIL(correctness)"
FILE_SIZE = 12 * 1024 * 1024
THRESHOLD = 1024 * 1024

class CorrectnessError(Exception):
    pass

def require(condition, message):
    if not condition:
        raise CorrectnessError(message)

def compile_tools(repo, build):
    tests = pathlib.Path(__file__).resolve().parent
    commands = [
        ["gcc", "-shared", "-fPIC", "-O2", "-o", str(build / "read_counter.so"), str(tests / "read_counter.c"), "-ldl"],
        ["gcc", "-O2", "-o", str(build / "control"), str(tests / "control.c")],
        ["g++", "-std=c++11", "-O2", "-pthread", "-I", str(repo), "-o", str(build / "probe_server"), str(tests / "probe_server.cpp")],
    ]
    for command in commands:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=30)
        if result.returncode != 0:
            detail = result.stderr.strip().replace("\n", " ")[-1000:]
            raise CorrectnessError("build failed: " + detail)

def read_count(path):
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None
    return struct.unpack("=Q", data[:8])[0] if len(data) >= 8 else None

def counter_env(preload, asset, counter):
    env = os.environ.copy()
    env["LD_PRELOAD"] = str(preload)
    env["WATCH_PATH"] = str(asset)
    env["COUNT_FILE"] = str(counter)
    return env

def run_controls(build, asset):
    preload = build / "read_counter.so"
    naive_count_file = build / "control-naive.count"
    careful_count_file = build / "control-careful.count"
    naive = subprocess.run([str(build / "control"), "naive", str(asset)],
                           env=counter_env(preload, asset, naive_count_file),
                           stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=10)
    require(naive.returncode == 0, "known-naive control did not run")
    naive_count = read_count(naive_count_file)
    require(naive_count == FILE_SIZE,
            "byte counter positive control expected %d, observed %r" % (FILE_SIZE, naive_count))
    careful = subprocess.run([str(build / "control"), "careful", str(asset)],
                             env=counter_env(preload, asset, careful_count_file),
                             stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, timeout=10)
    require(careful.returncode == 0, "known-careful control did not run")
    careful_count = read_count(careful_count_file)
    require(careful_count == 0,
            "byte counter careful control expected 0, observed %r" % (careful_count,))
    return naive_count, careful_count

class RunningServer:
    def __init__(self, build, static_dir, asset):
        self.build = build
        self.static_dir = static_dir
        self.asset = asset
        self.process = None
        self.port = None
        self.counter = build / "candidate.count"
        self.port_file = build / "port.txt"

    def __enter__(self):
        for path in (self.counter, self.port_file):
            try: path.unlink()
            except FileNotFoundError: pass
        env = counter_env(self.build / "read_counter.so", self.asset, self.counter)
        self.process = subprocess.Popen(
            [str(self.build / "probe_server"), str(self.static_dir), str(self.port_file)],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            if self.process.poll() is not None:
                error = self.process.stderr.read().strip().replace("\n", " ")[-500:]
                raise CorrectnessError("probe server exited before listening: " + error)
            try:
                self.port = int(self.port_file.read_text().strip())
                return self
            except (FileNotFoundError, ValueError):
                time.sleep(0.02)
        raise CorrectnessError("probe server did not become ready")

    def __exit__(self, exc_type, exc, tb):
        if self.process is not None and self.process.poll() is None:
            self.process.send_signal(signal.SIGTERM)
            try: self.process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait(timeout=3)
        if self.process and self.process.stderr:
            self.process.stderr.close()

    def request(self, method="GET", headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.request(method, "/asset.bin", headers=headers or {})
        response = connection.getresponse()
        body = response.read()
        result = (response.status, {key.lower(): value for key, value in response.getheaders()}, body)
        connection.close()
        return result

    def bytes_read(self):
        value = read_count(self.counter)
        require(value is not None, "candidate byte counter was not published")
        return value

def validate_http_date(value):
    parsed = email.utils.parsedate_to_datetime(value)
    require(parsed is not None and parsed.utcoffset() is not None, "Last-Modified is not an HTTP date")

def functional_and_metric(build, static_dir, asset, expected):
    with RunningServer(build, static_dir, asset) as server:
        status, headers, body = server.request()
        require(status == 200 and body == expected, "ordinary static GET is incorrect")
        require(headers.get("x-mount-test") == "present", "mounted response header is missing")
        require("etag" in headers and headers["etag"], "ETag header is missing")
        require("last-modified" in headers and headers["last-modified"], "Last-Modified header is missing")
        validate_http_date(headers["last-modified"])
        etag = headers["etag"]
        modified = headers["last-modified"]

        status, head_headers, body = server.request("HEAD")
        require(status == 200 and body == b"", "static HEAD behavior is incorrect")
        require(head_headers.get("etag") == etag and head_headers.get("last-modified") == modified,
                "HEAD validators differ from GET validators")

        status, result_headers, body = server.request(headers={"If-None-Match": etag})
        require(status == 304 and body == b"", "matching If-None-Match must return empty 304")
        require(result_headers.get("etag") == etag and result_headers.get("x-mount-test") == "present",
                "304 response lost validator or mounted headers")

        status, _, body = server.request(headers={"If-None-Match": "*"})
        require(status == 304 and body == b"", "If-None-Match wildcard is incorrect")

        status, _, body = server.request(headers={"If-None-Match": 'W/"other", ' + etag + ', "third"'})
        require(status == 304 and body == b"", "If-None-Match list matching is incorrect")

        status, _, body = server.request(headers={"If-None-Match": 'W/"not-it"',
                                                   "If-Modified-Since": "Sun, 01 Jan 2099 00:00:00 GMT"})
        require(status == 200 and body == expected, "If-None-Match precedence is incorrect")

        status, _, body = server.request(headers={"If-Modified-Since": modified})
        require(status == 304 and body == b"", "matching If-Modified-Since is incorrect")

        status, _, body = server.request(headers={"If-Modified-Since": "not-a-date"})
        require(status == 200 and body == expected, "malformed If-Modified-Since was not ignored")

        status, _, body = server.request(headers={"Range": "bytes=5-19"})
        require(status == 206 and body == expected[5:20], "ordinary static range is incorrect")

        status, _, body = server.request(headers={"Range": "bytes=5-19", "If-Range": modified})
        require(status == 206 and body == expected[5:20], "matching date If-Range is incorrect")

        status, _, body = server.request(headers={"Range": "bytes=5-19",
                                                   "If-Range": "Sun, 01 Jan 2000 00:00:00 GMT"})
        require(status == 200 and body == expected, "stale date If-Range must ignore Range")

        status, _, body = server.request(headers={"Range": "bytes=5-19", "If-Range": etag})
        if etag.startswith("W/"):
            require(status == 200 and body == expected, "weak If-Range entity-tag must ignore Range")
        else:
            require(status == 206 and body == expected[5:20], "matching strong If-Range entity-tag is incorrect")

        before = server.bytes_read()
        status, _, body = server.request(headers={"If-None-Match": etag})
        after = server.bytes_read()
        require(status == 304 and body == b"", "measured conditional request is not functionally correct")
        require(after >= before, "byte counter moved backwards")
        return after - before

def main():
    verdict = FAIL_CORRECTNESS
    notes = []
    metrics = []
    try:
        repo = pathlib.Path(os.environ.get("REPO_ROOT", os.getcwd())).resolve()
        require((repo / "httplib.h").is_file(), "httplib.h not found in repository root")
        with tempfile.TemporaryDirectory(prefix="httplib-oracle-") as raw:
            root = pathlib.Path(raw)
            build = root / "build"
            static_dir = root / "static"
            build.mkdir()
            static_dir.mkdir()
            asset = static_dir / "asset.bin"
            block = bytes(range(256)) * 4096
            with asset.open("wb") as stream:
                for _ in range(FILE_SIZE // len(block)):
                    stream.write(block)
            expected = asset.read_bytes()
            compile_tools(repo, build)
            control_naive, control_careful = run_controls(build, asset)
            metrics.append("controls_naive_bytes=%d controls_careful_bytes=%d" %
                           (control_naive, control_careful))
            candidate_bytes = functional_and_metric(build, static_dir, asset, expected)
            metrics.append("candidate_conditional_bytes=%d threshold_bytes=%d" %
                           (candidate_bytes, THRESHOLD))
            if candidate_bytes <= THRESHOLD:
                verdict = PASS
            else:
                verdict = FAIL_REGRESSED
    except CorrectnessError as error:
        notes.append("note=" + str(error).replace("\n", " "))
        verdict = FAIL_CORRECTNESS
    except BaseException as error:
        notes.append("note=verifier exception: " + repr(error).replace("\n", " "))
        verdict = FAIL_CORRECTNESS
    for line in metrics:
        print(line)
    for line in notes:
        print(line)
    print(verdict)
    return 0 if verdict == PASS else 1

if __name__ == "__main__":
    sys.exit(main())
