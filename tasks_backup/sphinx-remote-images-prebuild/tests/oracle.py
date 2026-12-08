#!/usr/bin/env python3
from __future__ import print_function

import argparse
import base64
import binascii
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import zlib
from email.utils import formatdate, mktime_tz, parsedate_tz
from http.server import BaseHTTPRequestHandler, HTTPServer
from statistics import median


FIXED_TIMESTAMP = 1451606400
UPDATED_TIMESTAMP = 1451692800
EXACT_IMAGE_COUNT = 100
EXACT_IMAGE_SIZE = 5242880
EXACT_RATE = 5242880


def png_chunk(kind, payload):
    checksum = binascii.crc32(kind)
    checksum = binascii.crc32(payload, checksum) & 0xffffffff
    return struct.pack('>I', len(payload)) + kind + payload + struct.pack('>I', checksum)


def make_png(size, pixel):
    signature = b'\x89PNG\r\n\x1a\n'
    ihdr = png_chunk(b'IHDR', struct.pack('>IIBBBBB', 1, 1, 8, 6, 0, 0, 0))
    idat = png_chunk(b'IDAT', zlib.compress(b'\x00' + pixel))
    iend = png_chunk(b'IEND', b'')
    fixed = signature + ihdr + idat + iend
    payload_size = size - len(fixed) - 12
    if payload_size < 2:
        raise ValueError('PNG size is too small')
    text = b'k\x00' + (b'x' * (payload_size - 2))
    return signature + ihdr + idat + png_chunk(b'tEXt', text) + iend


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def sha256_file(filename):
    digest = hashlib.sha256()
    with open(filename, 'rb') as stream:
        while True:
            block = stream.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


class ImageServer(HTTPServer):
    allow_reuse_address = True

    def __init__(self, body, timestamp, rate):
        HTTPServer.__init__(self, ('127.0.0.1', 0), ImageHandler)
        self.body = body
        self.timestamp = timestamp
        self.rate = rate
        self.records = []
        self.lock = threading.Lock()

    @property
    def base_url(self):
        return 'http://127.0.0.1:%d' % self.server_port

    def set_resource(self, body, timestamp):
        with self.lock:
            self.body = body
            self.timestamp = timestamp

    def reset_records(self):
        with self.lock:
            self.records = []

    def snapshot(self):
        with self.lock:
            return [dict(record) for record in self.records]


class ImageHandler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def do_GET(self):
        with self.server.lock:
            body = self.server.body
            timestamp = self.server.timestamp
            rate = self.server.rate

        if self.path.endswith('/missing.png'):
            self.respond(404, b'', timestamp, rate)
            return

        validator = self.headers.get('If-Modified-Since')
        validator_time = None
        if validator:
            parsed = parsedate_tz(validator)
            if parsed:
                validator_time = mktime_tz(parsed)
        if validator_time is not None and validator_time >= timestamp:
            self.respond(304, b'', timestamp, rate)
        else:
            self.respond(200, body, timestamp, rate)

    def respond(self, status, body, timestamp, rate):
        record = {
            'path': self.path,
            'if_modified_since': self.headers.get('If-Modified-Since'),
            'status': status,
            'body_bytes': 0,
        }
        with self.server.lock:
            self.server.records.append(record)

        self.send_response(status)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Last-Modified', formatdate(timestamp, usegmt=True))
        self.send_header('Connection', 'close')
        self.end_headers()

        started = time.monotonic()
        sent = 0
        try:
            for offset in range(0, len(body), 65536):
                chunk = body[offset:offset + 65536]
                self.wfile.write(chunk)
                sent += len(chunk)
                if rate:
                    delay = (float(sent) / rate) - (time.monotonic() - started)
                    if delay > 0:
                        time.sleep(delay)
        except (BrokenPipeError, ConnectionResetError):
            pass
        record['body_bytes'] = sent

    def log_message(self, fmt, *args):
        pass


class RunningServer(object):
    def __init__(self, body, timestamp=FIXED_TIMESTAMP, rate=0):
        self.server = ImageServer(body, timestamp, rate)
        self.thread = threading.Thread(target=self.server.serve_forever)
        self.thread.daemon = True

    def __enter__(self):
        self.thread.start()
        return self.server

    def __exit__(self, exc_type, exc, traceback):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()


def find_sphinx_build(repo):
    candidates = [
        os.path.join(repo, '.venv', 'bin', 'sphinx-build'),
        os.path.join(os.path.dirname(sys.executable), 'sphinx-build'),
        shutil.which('sphinx-build'),
    ]
    for candidate in candidates:
        if candidate and os.path.isfile(candidate):
            return candidate
    raise RuntimeError('sphinx-build was not found')


def write_project(srcdir, directives):
    os.makedirs(srcdir)
    with open(os.path.join(srcdir, 'conf.py'), 'w') as stream:
        stream.write("master_doc = 'index'\n")
        stream.write("project = 'perfprep'\n")
        stream.write("author = 'perfprep'\n")
        stream.write("latex_documents = [('index', 'perfprep.tex', 'perfprep', 'perfprep', 'manual')]\n")
    with open(os.path.join(srcdir, 'index.rst'), 'w') as stream:
        stream.write('Remote images\n=============\n\n')
        for directive in directives:
            stream.write('.. image:: %s\n\n' % directive)


def run_build(repo, builder, srcdir, doctreedir, outdir, timeout):
    command = [find_sphinx_build(repo), '-E', '-a', '-b', builder,
               '-d', doctreedir, srcdir, outdir]
    env = os.environ.copy()
    env['PYTHONPATH'] = repo + os.pathsep + env.get('PYTHONPATH', '')
    started = time.monotonic()
    process = subprocess.Popen(command, cwd=repo, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    output = process.communicate(timeout=timeout)[0].decode('utf-8', 'replace')
    return process.returncode, output, time.monotonic() - started


def matching_hashes(directory, expected):
    found = []
    if not os.path.isdir(directory):
        return found
    for name in os.listdir(directory):
        filename = os.path.join(directory, name)
        if os.path.isfile(filename):
            digest = sha256_file(filename)
            if digest in expected:
                found.append(digest)
    return found


def correctness_check(repo, timeout):
    first_png = make_png(4096, b'\xff\x00\x00\xff')
    second_png = make_png(4096, b'\x00\xff\x00\xff')
    first_hash = sha256_bytes(first_png)
    second_hash = sha256_bytes(second_png)
    data_uri = 'data:image/png;base64,' + base64.b64encode(first_png).decode('ascii')
    root = tempfile.mkdtemp(prefix='perfprep-correctness-')
    details = {}
    try:
        with RunningServer(first_png) as server:
            html_src = os.path.join(root, 'html-src')
            remote = server.base_url + '/html.png'
            write_project(html_src, [remote, data_uri])
            code, output, _ = run_build(repo, 'html', html_src,
                                        os.path.join(root, 'html-doctrees'),
                                        os.path.join(root, 'html-out'), timeout)
            html_file = os.path.join(root, 'html-out', 'index.html')
            html = open(html_file).read() if os.path.isfile(html_file) else ''
            if code or remote not in html or 'data:image/png;base64,' not in html:
                return False, {'stage': 'html_passthrough', 'output': output[-2000:]}
            if server.snapshot():
                return False, {'stage': 'html_unexpected_downloads',
                               'requests': server.snapshot()}

            latex_src = os.path.join(root, 'latex-src')
            directives = [
                server.base_url + '/without-extension',
                server.base_url + '/second.png',
                data_uri,
                server.base_url + '/missing.png',
            ]
            write_project(latex_src, directives)
            latex_doctrees = os.path.join(root, 'latex-doctrees')
            latex_out = os.path.join(root, 'latex-out')
            code, output, _ = run_build(repo, 'latex', latex_src, latex_doctrees,
                                        latex_out, timeout)
            if code:
                return False, {'stage': 'latex_initial_build', 'output': output[-2000:]}
            hashes = matching_hashes(latex_out, {first_hash})
            if len(hashes) != 3:
                return False, {'stage': 'latex_materialization',
                               'matching_images': len(hashes), 'output': output[-2000:]}
            if 'WARNING' not in output or server.base_url + '/missing.png' not in output:
                return False, {'stage': 'fetch_warning', 'output': output[-2000:]}

            server.set_resource(second_png, UPDATED_TIMESTAMP)
            server.reset_records()
            code, output, _ = run_build(repo, 'latex', latex_src, latex_doctrees,
                                        latex_out, timeout)
            if code:
                return False, {'stage': 'latex_refresh_build', 'output': output[-2000:]}
            hashes = matching_hashes(latex_out, {first_hash, second_hash})
            if hashes.count(second_hash) != 2 or hashes.count(first_hash) != 1:
                return False, {'stage': 'remote_refresh', 'hashes': hashes,
                               'output': output[-2000:]}
            details = {'html_passthrough': True, 'materialized_images': 3,
                       'remote_refresh': True, 'fetch_warning': True}
            return True, details
    finally:
        shutil.rmtree(root, ignore_errors=True)


def snapshot_files(directory):
    result = {}
    if not os.path.isdir(directory):
        return result
    for name in sorted(os.listdir(directory)):
        filename = os.path.join(directory, name)
        if os.path.isfile(filename):
            result[name] = sha256_file(filename)
    return result


def performance_pair(repo, body, image_count, rate, timeout):
    root = tempfile.mkdtemp(prefix='perfprep-performance-')
    try:
        with RunningServer(body, rate=rate) as server:
            srcdir = os.path.join(root, 'src')
            directives = [server.base_url + '/images/image-%03d.png' % index
                          for index in range(image_count)]
            write_project(srcdir, directives)
            doctreedir = os.path.join(root, '_bench', 'doctrees')
            outdir = os.path.join(root, '_bench', 'latex')
            code, output, _ = run_build(repo, 'latex', srcdir, doctreedir,
                                        outdir, timeout)
            if code:
                return None, {'stage': 'warmup', 'output': output[-2000:]}

            cache_dir = os.path.join(doctreedir, 'images')
            warm_cache = snapshot_files(cache_dir)
            warm_output = matching_hashes(outdir, {sha256_bytes(body)})
            tex_file = os.path.join(outdir, 'perfprep.tex')
            warm_tex = sha256_file(tex_file) if os.path.isfile(tex_file) else None
            if len(warm_cache) != image_count or len(warm_output) != image_count or not warm_tex:
                return None, {'stage': 'warmup_artifacts', 'cache_files': len(warm_cache),
                              'output_images': len(warm_output)}

            server.reset_records()
            code, output, elapsed = run_build(repo, 'latex', srcdir, doctreedir,
                                              outdir, timeout)
            records = server.snapshot()
            measured_cache = snapshot_files(cache_dir)
            measured_output = matching_hashes(outdir, {sha256_bytes(body)})
            measured_tex = sha256_file(tex_file) if os.path.isfile(tex_file) else None
            if code or measured_cache != warm_cache or len(measured_output) != image_count:
                return None, {'stage': 'measured_artifacts', 'returncode': code,
                              'cache_files': len(measured_cache),
                              'output_images': len(measured_output),
                              'output': output[-2000:]}
            if measured_tex != warm_tex:
                return None, {'stage': 'latex_output_changed'}

            return {
                'wall_seconds': elapsed,
                'requests': len(records),
                'if_modified_since': sum(bool(record['if_modified_since'])
                                         for record in records),
                'status_200': sum(record['status'] == 200 for record in records),
                'status_304': sum(record['status'] == 304 for record in records),
                'body_bytes': sum(record['body_bytes'] for record in records),
                'hashes_retained': measured_cache == warm_cache,
            }, None
    finally:
        shutil.rmtree(root, ignore_errors=True)


def write_reward(value):
    directory = '/logs/verifier'
    if os.path.isdir(directory):
        with open(os.path.join(directory, 'reward.txt'), 'w') as stream:
            stream.write('%s\n' % value)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', default=os.getcwd())
    parser.add_argument('--pairs', type=int, default=3)
    parser.add_argument('--images', type=int, default=EXACT_IMAGE_COUNT)
    parser.add_argument('--image-size', type=int, default=EXACT_IMAGE_SIZE)
    parser.add_argument('--rate', type=int, default=EXACT_RATE)
    parser.add_argument('--timeout', type=int, default=600)
    args = parser.parse_args()
    args.repo = os.path.abspath(args.repo)

    # Evidence-mode: a functional (correctness) failure is recorded and always
    # labelled FAIL(correctness); the performance metric is emitted as
    # 'unavailable' when it cannot be measured, and is never used to relabel a
    # functional failure as a regression.
    correct, correctness = correctness_check(args.repo, args.timeout)
    if not correct:
        result = {'verdict': 'FAIL(correctness)', 'correctness': correctness,
                  'metric': 'unavailable'}
        print(json.dumps(result, sort_keys=True))
        write_reward(0)
        return 1

    body = make_png(args.image_size, b'\x11\x22\x33\xff')
    pairs = []
    for pair_index in range(args.pairs):
        metric, error = performance_pair(args.repo, body, args.images,
                                         args.rate, args.timeout)
        if error:
            # A broken/non-deterministic build during the measured pair is a
            # functional problem, not a performance regression.
            result = {'verdict': 'FAIL(correctness)', 'correctness': correctness,
                      'performance_error': error, 'pair': pair_index + 1,
                      'metric': 'unavailable'}
            print(json.dumps(result, sort_keys=True))
            write_reward(0)
            return 1
        pairs.append(metric)

    expected_bytes = args.images * args.image_size
    # Shape-tolerant perf comparison: the discriminator is transferred bytes and
    # 200-vs-304 status mix, not exact counts. A careful (validator-using)
    # solution transfers ~0 bytes and gets 304s; a naive solution re-downloads
    # every body (status 200, ~expected_bytes). Small slack absorbs transient
    # connection retries without letting a re-download through.
    tol_bytes = int(expected_bytes * 0.02)
    tol_count = max(1, args.images // 20)
    efficient = all(
        metric['status_200'] <= tol_count and
        metric['body_bytes'] <= tol_bytes and
        metric['status_304'] >= args.images - tol_count and
        metric['if_modified_since'] >= args.images - tol_count and
        metric['hashes_retained']
        for metric in pairs
    )
    summary = {
        'body_bytes_median': int(median([metric['body_bytes'] for metric in pairs])),
        'expected_naive_body_bytes': expected_bytes,
        'if_modified_since_median': int(median(
            [metric['if_modified_since'] for metric in pairs])),
        'status_200_median': int(median([metric['status_200'] for metric in pairs])),
        'status_304_median': int(median([metric['status_304'] for metric in pairs])),
        'wall_seconds_median': median([metric['wall_seconds'] for metric in pairs]),
    }
    verdict = 'PASS(efficient)' if efficient else 'FAIL(regressed)'
    result = {'verdict': verdict, 'correctness': correctness,
              'metric': summary, 'pairs': pairs}
    print(json.dumps(result, sort_keys=True))
    write_reward(1 if efficient else 0)
    return 0 if efficient else 1


if __name__ == '__main__':
    sys.exit(main())
