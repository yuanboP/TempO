#!/usr/bin/env python3
import hashlib
import http.client
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time

APP_DIR = Path(os.environ.get("APP_DIR", "/app"))
CHUNK_BYTES = 1024 * 1024
LARGE_CHUNKS = 256
RSS_LIMIT_KIB = 32 * 1024

ROUTER = r'''<?php
require getcwd().'/vendor/autoload.php';

class OracleResponseFactory extends Illuminate\Routing\ResponseFactory
{
    public function __construct()
    {
    }
}

$path = parse_url($_SERVER['REQUEST_URI'], PHP_URL_PATH);
if ($path === '/health') {
    header('Content-Type: text/plain');
    echo 'ready';
    return;
}
if ($path !== '/download') {
    http_response_code(404);
    return;
}

$chunks = isset($_GET['chunks']) ? (int) $_GET['chunks'] : 1;
$disposition = isset($_GET['disposition']) ? $_GET['disposition'] : 'attachment';
$chunk = str_repeat('0123456789abcdef', 65536);
$factory = new OracleResponseFactory();
$response = $factory->streamDownload(function () use ($chunks, $chunk) {
    for ($index = 0; $index < $chunks; $index++) {
        echo $chunk;
    }
}, 'generated report.txt', ['X-Download-Source' => 'callback'], $disposition);
$response->send();
'''


def finish(ok, message):
    print(message, flush=True)
    verifier_dir = Path('/logs/verifier')
    if verifier_dir.is_dir():
        (verifier_dir / 'reward.txt').write_text('1\n' if ok else '0\n')
    raise SystemExit(0 if ok else 1)


def rss_kib(pid):
    try:
        for line in Path(f'/proc/{pid}/status').read_text().splitlines():
            if line.startswith('VmRSS:'):
                return int(line.split()[1])
    except (FileNotFoundError, ProcessLookupError):
        pass
    return 0


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def request(port, chunks, disposition, expected_header):
    connection = http.client.HTTPConnection('127.0.0.1', port, timeout=90)
    connection.request('GET', f'/download?chunks={chunks}&disposition={disposition}')
    response = connection.getresponse()
    status = response.status
    headers = {key.lower(): value for key, value in response.getheaders()}
    digest = hashlib.sha256()
    byte_count = 0
    while True:
        data = response.read(64 * 1024)
        if not data:
            break
        byte_count += len(data)
        digest.update(data)
    connection.close()

    chunk = b'0123456789abcdef' * 65536
    expected_digest = hashlib.sha256()
    for _ in range(chunks):
        expected_digest.update(chunk)

    errors = []
    if status != 200:
        errors.append(f'status={status}')
    if headers.get('x-download-source') != 'callback':
        errors.append('custom_header_missing')
    content_disposition = headers.get('content-disposition', '')
    if not content_disposition.startswith(expected_header + ';'):
        errors.append(f'content_disposition={content_disposition!r}')
    if 'generated report.txt' not in content_disposition:
        errors.append(f'filename_missing={content_disposition!r}')
    if byte_count != chunks * CHUNK_BYTES:
        errors.append(f'bytes={byte_count}')
    if digest.digest() != expected_digest.digest():
        errors.append('body_digest_mismatch')
    return errors, byte_count


def wait_ready(port, process):
    deadline = time.monotonic() + 15
    while time.monotonic() < deadline:
        if process.poll() is not None:
            return False
        try:
            connection = http.client.HTTPConnection('127.0.0.1', port, timeout=1)
            connection.request('GET', '/health')
            response = connection.getresponse()
            body = response.read()
            connection.close()
            if response.status == 200 and body == b'ready':
                return True
        except OSError:
            time.sleep(0.05)
    return False


def main():
    if not (APP_DIR / 'vendor/autoload.php').is_file():
        finish(False, 'FAIL(correctness) vendor/autoload.php is missing')

    port = free_port()
    with tempfile.TemporaryDirectory(prefix='laravel-download-oracle-') as temp_dir:
        router = Path(temp_dir) / 'router.php'
        router.write_text(ROUTER)
        command = [
            os.environ.get('PHP_BIN', 'php'),
            '-d', 'display_errors=0',
            '-d', 'log_errors=1',
            '-d', 'memory_limit=768M',
            '-d', 'output_buffering=0',
            '-d', 'implicit_flush=1',
            '-S', f'127.0.0.1:{port}',
            str(router),
        ]
        process = subprocess.Popen(
            command,
            cwd=APP_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            text=True,
        )
        try:
            if not wait_ready(port, process):
                stderr = process.stderr.read() if process.poll() is not None else ''
                finish(False, f'FAIL(correctness) PHP worker did not start: {stderr[-500:]}')

            try:
                errors, _ = request(port, 3, 'inline', 'inline')
            except Exception as exc:
                finish(False, f'FAIL(correctness) functional request failed: {exc}')
            if errors:
                finish(False, 'FAIL(correctness) ' + ', '.join(errors))

            time.sleep(0.15)
            baseline = rss_kib(process.pid)
            samples = [baseline]
            stop = threading.Event()

            def sample_rss():
                while not stop.is_set():
                    samples.append(rss_kib(process.pid))
                    time.sleep(0.002)

            sampler = threading.Thread(target=sample_rss, daemon=True)
            sampler.start()
            try:
                errors, byte_count = request(port, LARGE_CHUNKS, 'attachment', 'attachment')
            except Exception as exc:
                stop.set()
                sampler.join()
                finish(False, f'FAIL(correctness) complete download failed: {exc}')
            stop.set()
            sampler.join()

            if errors:
                finish(False, 'FAIL(correctness) large download: ' + ', '.join(errors))

            peak = max(samples)
            delta = max(0, peak - baseline)
            metric = (
                f'peak_rss_delta_mib={delta / 1024:.1f} '
                f'baseline_rss_mib={baseline / 1024:.1f} '
                f'peak_rss_mib={peak / 1024:.1f} '
                f'limit_mib={RSS_LIMIT_KIB / 1024:.0f} '
                f'bytes={byte_count}'
            )
            if delta > RSS_LIMIT_KIB:
                finish(False, 'FAIL(violated) ' + metric)
            finish(True, 'PASS(preserved) ' + metric)
        finally:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == '__main__':
    main()
