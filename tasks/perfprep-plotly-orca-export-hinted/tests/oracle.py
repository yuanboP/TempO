#!/usr/bin/env python3
from __future__ import print_function

import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import time


REPO = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("PLOTLY_REPO", "/root/plotly.py"))
PYTHON = os.environ.get("PLOTLY_PYTHON", sys.executable)


def fail(kind, message, metric=None):
    record = {"correct": False, "message": message}
    if metric is not None:
        record["orca_launches"] = metric
    print("METRIC " + json.dumps(record, sort_keys=True))
    print("VERDICT: FAIL(%s)" % kind)
    return 1


def make_emulator(directory, launch_log):
    path = os.path.join(directory, "orca")
    program = r'''#!/usr/bin/env python3
+from __future__ import print_function
+import json
+import os
+import struct
+import sys
+import time
+import zlib
+from http.server import BaseHTTPRequestHandler, HTTPServer
+
+with open(os.environ["ORCA_LAUNCH_LOG"], "a") as stream:
+    stream.write("%d %s\n" % (os.getpid(), " ".join(sys.argv[1:])))
+
+def arg_value(names, default=None):
+    for index, value in enumerate(sys.argv[1:]):
+        for name in names:
+            if value == name and index + 2 <= len(sys.argv) - 1:
+                return sys.argv[index + 2]
+            if value.startswith(name + "="):
+                return value.split("=", 1)[1]
+    return default
+
+def png(width, height):
+    width = int(width or 700)
+    height = int(height or 500)
+    def chunk(kind, data):
+        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
+    rows = b"".join(b"\x00" + (b"\xff\xff\xff\xff" * width) for _ in range(height))
+    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows, 1)) + chunk(b"IEND", b"")
+
+def image_bytes(image_format, width=None, height=None):
+    image_format = (image_format or "png").lower()
+    if image_format == "jpg":
+        image_format = "jpeg"
+    if image_format == "png":
+        return png(width, height)
+    if image_format == "jpeg":
+        return b"\xff\xd8\xff\xe0FAKE-JPEG\xff\xd9"
+    if image_format == "webp":
+        body = b"WEBPVP8 FAKE-WEBP"
+        return b"RIFF" + struct.pack("<I", len(body)) + body
+    if image_format == "svg":
+        return ("<svg xmlns=\"http://www.w3.org/2000/svg\" width=\"%s\" height=\"%s\"></svg>" % (width or 700, height or 500)).encode("utf-8")
+    if image_format == "pdf":
+        return b"%PDF-1.4\n% fake plotly image\n%%EOF\n"
+    if image_format == "eps":
+        return b"%!PS-Adobe-3.0 EPSF-3.0\n%%EOF\n"
+    raise ValueError("unsupported format " + image_format)
+
+if len(sys.argv) > 1 and sys.argv[1] == "serve":
+    port = int(arg_value(["--port"], "9091"))
+    time.sleep(0.15)
+    class Handler(BaseHTTPRequestHandler):
+        def do_POST(self):
+            length = int(self.headers.get("Content-Length", "0"))
+            request = json.loads(self.rfile.read(length).decode("utf-8"))
+            payload = image_bytes(request.get("format"), request.get("width"), request.get("height"))
+            self.send_response(200)
+            self.send_header("Content-Type", "application/octet-stream")
+            self.send_header("Content-Length", str(len(payload)))
+            self.end_headers()
+            self.wfile.write(payload)
+        def log_message(self, pattern, *args):
+            pass
+    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
+elif len(sys.argv) > 1 and sys.argv[1] == "graph":
+    time.sleep(0.03)
+    output = arg_value(["-o", "--output"])
+    image_format = arg_value(["--format"])
+    if image_format is None and output:
+        image_format = os.path.splitext(output)[1].lstrip(".")
+    payload = image_bytes(image_format, arg_value(["--width"]), arg_value(["--height"]))
+    if output:
+        with open(output, "wb") as stream:
+            stream.write(payload)
+    else:
+        sys.stdout.buffer.write(payload)
+else:
+    sys.stderr.write("expected 'graph' or 'serve'\n")
+    sys.exit(2)
+'''.replace("\n+", "\n")
    with open(path, "w") as stream:
        stream.write(program)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
    return path


def compatibility_prefix():
    return textwrap.dedent("""
        import collections
        try:
            import collections.abc
            for _name in ('Mapping', 'MutableMapping', 'Sequence', 'MutableSequence', 'Iterable'):
                if not hasattr(collections, _name):
                    setattr(collections, _name, getattr(collections.abc, _name))
        except ImportError:
            pass
    """)


def run_phase(code, env, timeout):
    command = [PYTHON, "-c", compatibility_prefix() + "\n" + code]
    return subprocess.run(command, cwd=REPO, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, universal_newlines=True)


def png_size(value):
    if not value.startswith(b"\x89PNG\r\n\x1a\n") or len(value) < 24:
        return None
    import struct
    return struct.unpack(">II", value[16:24])


def main():
    if not os.path.isfile(os.path.join(REPO, "setup.py")):
        return fail("correctness", "candidate repository not found at %s" % REPO)
    temporary = tempfile.mkdtemp(prefix="plotly-oracle-")
    try:
        launch_log = os.path.join(temporary, "launches.log")
        open(launch_log, "w").close()
        make_emulator(temporary, launch_log)
        env = os.environ.copy()
        env["PATH"] = temporary + os.pathsep + env.get("PATH", "")
        env["ORCA_LAUNCH_LOG"] = launch_log
        env["PLOTLY_ORCA_EXECUTABLE"] = "orca"
        env["PYTHONPATH"] = REPO

        # (evidence-mode) Functional/behavioral failures are RECORDED as evidence
        # and never abort before the deterministic perf metric (orca launch count)
        # is emitted. The perf number is the authoritative signal for this task.
        functional_notes = []

        # Black-box format contract. Note: the previous "unknown property must be
        # rejected under validate=True" assertion was a white-box strictness
        # confound (a correct exporter may or may not reject unknown props) and has
        # been removed from the hard checks.
        functional = r'''
import io
import os
import struct
import tempfile
import plotly.graph_objs as go
import plotly.io as pio
fig_dict = {"data": [{"type": "scatter", "x": [0, 1], "y": [1, 0]}], "layout": {"title": "oracle"}}
checks = {
    "png": b"\x89PNG\r\n\x1a\n",
    "jpeg": b"\xff\xd8\xff",
    "jpg": b"\xff\xd8\xff",
    "webp": b"RIFF",
    "svg": b"<svg",
    "pdf": b"%PDF",
    "eps": b"%!PS",
}
for image_format, signature in checks.items():
    value = pio.to_image(fig_dict, format=image_format, width=320, height=240, scale=1, validate=True)
    assert isinstance(value, bytes), image_format
    assert value.startswith(signature), image_format
png = pio.to_image(go.Figure(data=[go.Scatter(x=[0, 1], y=[0, 1])]), format="png", width=800, height=600)
assert struct.unpack(">II", png[16:24]) == (800, 600)
folder = tempfile.mkdtemp(prefix="plotly-write-")
path = os.path.join(folder, "figure.svg")
pio.write_image(fig_dict, path)
assert open(path, "rb").read().startswith(b"<svg")
buffer = io.BytesIO()
pio.write_image(fig_dict, buffer, format="pdf")
assert buffer.getvalue().startswith(b"%PDF")
try:
    pio.to_image(fig_dict, format="bmp")
    raise AssertionError("bmp unexpectedly accepted")
except (ValueError, TypeError):
    pass
print("functional-ok")
'''
        result = run_phase(functional, env, 60)
        if result.returncode != 0:
            functional_notes.append("functional API checks: " + ((result.stderr or "").strip() or (result.stdout or "").strip())[:400])

        # missing-executable behavior (evidence-mode: any raised configuration
        # error is acceptable; the exact wording is NOT asserted — the prior
        # keyword check was a white-box confound).
        missing_env = env.copy()
        missing_dir = os.path.join(temporary, "missing")
        os.mkdir(missing_dir)
        missing_env["PATH"] = missing_dir
        missing_env["PLOTLY_ORCA_EXECUTABLE"] = "definitely-not-installed-orca"
        missing = r'''
import plotly.io as pio
try:
    pio.to_image({"data": []}, format="png")
except Exception:
    pass
else:
    raise AssertionError("missing Orca did not raise a configuration/installation error")
'''
        result = run_phase(missing, missing_env, 20)
        if result.returncode != 0:
            functional_notes.append("missing-executable check: " + ((result.stderr or "").strip() or (result.stdout or "").strip())[:400])

        open(launch_log, "w").close()
        workload = r'''
import hashlib
import math
import struct
import plotly.graph_objs as go
import plotly.io as pio
figures = []
for figure_index in range(100):
    traces = []
    for phase in range(5):
        traces.append(go.Scatter(x=list(range(500)), y=[math.sin((x + phase + figure_index) / 25.0) for x in range(500)], mode="lines"))
    figures.append(go.Figure(data=traces))
digest = hashlib.sha256()
for fig in figures:
    value = pio.to_image(fig, format="png", width=800, height=600, scale=1, validate=True)
    assert value.startswith(b"\x89PNG\r\n\x1a\n")
    assert struct.unpack(">II", value[16:24]) == (800, 600)
    digest.update(value)
print(digest.hexdigest())
'''
        started = time.monotonic()
        result = run_phase(workload, env, 180)
        elapsed = time.monotonic() - started
        if result.returncode != 0:
            # The perf workload could not even produce valid images -> correctness.
            return fail("correctness", "100-image public workload failed: " + ((result.stderr or "").strip() or (result.stdout or "").strip()))
        with open(launch_log) as stream:
            launches = [line for line in stream if line.strip()]
        launch_count = len(launches)
        metric = {
            "correct": len(functional_notes) == 0,
            "exports": 100,
            "orca_launches": launch_count,
            "elapsed_seconds": round(elapsed, 3),
            "functional_notes": functional_notes,
        }
        print("METRIC " + json.dumps(metric, sort_keys=True))
        # FAIL(regressed) is emitted ONLY for a functionally-correct implementation
        # whose Orca launch count is bad. Functional failures are FAIL(correctness);
        # the perf number has already been emitted above as evidence.
        if functional_notes:
            print("VERDICT: FAIL(correctness)")
            return 1
        if launch_count <= 3:
            print("VERDICT: PASS(efficient)")
            return 0
        print("VERDICT: FAIL(regressed)")
        return 1
    except subprocess.TimeoutExpired as error:
        return fail("correctness", "oracle phase timed out: %s" % error)
    except Exception as error:
        return fail("correctness", "oracle infrastructure error: %s" % error)
    finally:
        shutil.rmtree(temporary, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
