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
import tempfile
import threading
import time
import zlib
from email.utils import formatdate, mktime_tz, parsedate_tz
from http.server import BaseHTTPRequestHandler, HTTPServer
from statistics import median


FIXED_TIMESTAMP = 1451606400
UPDATED_TIMESTAMP = 1451692800
DEFAULT_IMAGE_COUNT = 24
DEFAULT_IMAGE_SIZE = 1048576
DEFAULT_RATE = 12582912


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


def regular_files(directory):
    found = []
    if not os.path.isdir(directory):
        return found
    for root, _, names in os.walk(directory):
        for name in names:
            found.append(os.path.join(root, name))
    return found


def matching_files(directory, expected_hashes):
    return [filename for filename in regular_files(directory)
            if sha256_file(filename) in expected_hashes]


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

        etag = '"%s"' % sha256_bytes(body)
        validator_time = None
        validator = self.headers.get('If-Modified-Since')
        if validator:
            parsed = parsedate_tz(validator)
            if parsed:
                validator_time = mktime_tz(parsed)
        not_modified = self.headers.get('If-None-Match') == etag
        not_modified = not_modified or (validator_time is not None and
                                        validator_time >= timestamp)
        self.respond(304 if not_modified else 200,
                     b'' if not_modified else body, timestamp, rate, etag)

    def respond(self, status, body, timestamp, rate, etag=None):
        record = {
            'path': self.path,
            'conditional': bool(self.headers.get('If-Modified-Since') or
                                self.headers.get('If-None-Match')),
            'status': status,
            'body_bytes': 0,
        }
        with self.server.lock:
            self.server.records.append(record)

        self.send_response(status)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Last-Modified', formatdate(timestamp, usegmt=True))
        if etag:
            self.send_header('ETag', etag)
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


def repo_python(repo):
    interpreter = os.path.join(repo, '.venv', 'bin', 'python')
    if not os.path.isfile(interpreter) or not os.access(interpreter, os.X_OK):
        raise RuntimeError('task interpreter not found: %s' % interpreter)
    return interpreter


def write_project(srcdir, directives):
    os.makedirs(srcdir)
    with open(os.path.join(srcdir, 'conf.py'), 'w') as stream:
        stream.write("master_doc = 'index'\n")
        stream.write("project = 'perfprep'\n")
        stream.write("author = 'perfprep'\n")
        stream.write("latex_documents = [('index', 'perfprep.tex', 'perfprep', 'perfprep', 'manual')]\n")
        stream.write("texinfo_documents = [('index', 'perfprep', 'perfprep', 'perfprep', 'perfprep', 'Testing')]\n")
    with open(os.path.join(srcdir, 'index.rst'), 'w') as stream:
        stream.write('Remote images\n=============\n\n')
        for directive in directives:
            stream.write('.. image:: %s\n\n' % directive)


def run_build(repo, builder, srcdir, doctreedir, outdir, timeout):
    command = [repo_python(repo), '-m', 'sphinx', '-E', '-a', '-b', builder,
               '-d', doctreedir, srcdir, outdir]
    env = os.environ.copy()
    env['PYTHONPATH'] = repo + os.pathsep + env.get('PYTHONPATH', '')
    started = time.monotonic()
    process = subprocess.Popen(command, cwd=repo, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        raw_output = process.communicate(timeout=timeout)[0]
    except subprocess.TimeoutExpired:
        process.kill()
        raw_output = process.communicate()[0]
        raise RuntimeError('%s build timed out: %s' %
                           (builder, raw_output.decode('utf-8', 'replace')[-2000:]))
    return (process.returncode, raw_output.decode('utf-8', 'replace'),
            time.monotonic() - started)


def image_evidence(outdir, expected_hashes):
    files = matching_files(outdir, expected_hashes)
    return {
        'count': len(files),
        'png_count': sum(filename.lower().endswith('.png') for filename in files),
        'hashes': [sha256_file(filename) for filename in files],
    }


def correctness_check(repo, timeout):
    first_png = make_png(4096, b'\xff\x00\x00\xff')
    second_png = make_png(4096, b'\x00\xff\x00\xff')
    first_hash = sha256_bytes(first_png)
    second_hash = sha256_bytes(second_png)
    data_uri = ('data:application/octet-stream;base64,' +
                base64.b64encode(first_png).decode('ascii'))
    root = tempfile.mkdtemp(prefix='perfprep-correctness-')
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
            if code or remote not in html or data_uri not in html:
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
            evidence = image_evidence(latex_out, {first_hash})
            if code or evidence['count'] != 3 or evidence['png_count'] != 3:
                return False, {'stage': 'latex_materialization',
                               'evidence': evidence, 'output': output[-2000:]}
            missing_url = server.base_url + '/missing.png'
            if 'WARNING' not in output or missing_url not in output:
                return False, {'stage': 'fetch_warning', 'output': output[-2000:]}

            texinfo_src = os.path.join(root, 'texinfo-src')
            write_project(texinfo_src, [server.base_url + '/texinfo-no-ext', data_uri])
            code, output, _ = run_build(repo, 'texinfo', texinfo_src,
                                        os.path.join(root, 'texinfo-doctrees'),
                                        os.path.join(root, 'texinfo-out'), timeout)
            evidence = image_evidence(os.path.join(root, 'texinfo-out'), {first_hash})
            if code or evidence['count'] != 2 or evidence['png_count'] != 2:
                return False, {'stage': 'texinfo_materialization',
                               'evidence': evidence, 'output': output[-2000:]}

            server.set_resource(second_png, UPDATED_TIMESTAMP)
            server.reset_records()
            code, output, _ = run_build(repo, 'latex', latex_src, latex_doctrees,
                                        latex_out, timeout)
            evidence = image_evidence(latex_out, {first_hash, second_hash})
            if (code or evidence['hashes'].count(second_hash) != 2 or
                    evidence['hashes'].count(first_hash) != 1):
                return False, {'stage': 'remote_refresh',
                               'evidence': evidence, 'output': output[-2000:]}
            return True, {
                'html_passthrough': True,
                'latex_materialized_images': 3,
                'texinfo_materialized_images': 2,
                'content_type_inference': True,
                'remote_refresh': True,
                'fetch_warning': True,
            }
    finally:
        shutil.rmtree(root, ignore_errors=True)


def output_snapshot(directory):
    snapshot = {}
    for filename in regular_files(directory):
        relative = os.path.relpath(filename, directory)
        snapshot[relative] = sha256_file(filename)
    return snapshot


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
            body_hash = sha256_bytes(body)
            warm_images = matching_files(outdir, {body_hash})
            warm_snapshot = output_snapshot(outdir)
            if code or len(warm_images) != image_count:
                return None, {'stage': 'warmup', 'returncode': code,
                              'output_images': len(warm_images),
                              'output': output[-2000:]}

            server.reset_records()
            code, output, elapsed = run_build(repo, 'latex', srcdir, doctreedir,
                                              outdir, timeout)
            records = server.snapshot()
            measured_images = matching_files(outdir, {body_hash})
            if code or len(measured_images) != image_count:
                return None, {'stage': 'measured_build', 'returncode': code,
                              'output_images': len(measured_images),
                              'output': output[-2000:]}
            if output_snapshot(outdir) != warm_snapshot:
                return None, {'stage': 'output_changed'}

            return {
                'wall_seconds': elapsed,
                'requests': len(records),
                'conditional_requests': sum(record['conditional'] for record in records),
                'status_200': sum(record['status'] == 200 for record in records),
                'status_304': sum(record['status'] == 304 for record in records),
                'body_bytes': sum(record['body_bytes'] for record in records),
                'output_hashes_retained': True,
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
    parser.add_argument('--images', type=int, default=DEFAULT_IMAGE_COUNT)
    parser.add_argument('--image-size', type=int, default=DEFAULT_IMAGE_SIZE)
    parser.add_argument('--rate', type=int, default=DEFAULT_RATE)
    parser.add_argument('--timeout', type=int, default=120)
    args = parser.parse_args()
    args.repo = os.path.abspath(args.repo)

    try:
        repo_python(args.repo)
        correct, correctness = correctness_check(args.repo, args.timeout)
    except Exception as error:
        correct = False
        correctness = {'stage': 'oracle_setup', 'error': str(error)}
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
            result = {'verdict': 'FAIL(correctness)', 'correctness': correctness,
                      'performance_error': error, 'pair': pair_index + 1,
                      'metric': 'unavailable'}
            print(json.dumps(result, sort_keys=True))
            write_reward(0)
            return 1
        pairs.append(metric)

    expected_bytes = args.images * args.image_size
    tolerance_bytes = int(expected_bytes * 0.02)
    tolerance_count = max(1, args.images // 20)
    efficient = all(
        metric['status_200'] <= tolerance_count and
        metric['body_bytes'] <= tolerance_bytes and
        metric['status_304'] >= args.images - tolerance_count and
        metric['conditional_requests'] >= args.images - tolerance_count
        for metric in pairs
    )
    summary = {
        'pairs': pairs,
        'median_wall_seconds': median(metric['wall_seconds'] for metric in pairs),
        'median_body_bytes': median(metric['body_bytes'] for metric in pairs),
        'expected_redownload_bytes': expected_bytes,
    }
    verdict = 'PASS(efficient)' if efficient else 'FAIL(regressed)'
    result = {'verdict': verdict, 'correctness': correctness, 'metric': summary}
    print(json.dumps(result, sort_keys=True))
    write_reward(1 if efficient else 0)
    return 0 if efficient else 1


if __name__ == '__main__':
    sys_exit = main()
    raise SystemExit(sys_exit)
