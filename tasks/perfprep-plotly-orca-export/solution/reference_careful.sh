#!/usr/bin/env bash
set -euo pipefail
repo="${1:-.}"
mkdir -p "$repo/plotly/io"
cat > "$repo/plotly/io/__init__.py" <<'PY'
from __future__ import absolute_import
from ._orca import to_image, write_image
__all__ = ["to_image", "write_image"]
PY
cat > "$repo/plotly/io/_orca.py" <<'PY'
from __future__ import absolute_import
import atexit
import json
import os
import shutil
import socket
import subprocess
import threading
import time
import psutil
import requests
from plotly.utils import PlotlyJSONEncoder
_FORMATS = {"png", "jpeg", "jpg", "webp", "svg", "pdf", "eps"}
_lock = threading.RLock()
_process = None
_port = None
_timer = None
def _figure_dict(fig, validate):
    if validate:
        from plotly.graph_objs import Figure
        if isinstance(fig, Figure):
            return fig.to_plotly_json()
        if isinstance(fig, dict):
            return Figure(data=fig.get("data"), layout=fig.get("layout"), frames=fig.get("frames")).to_plotly_json()
        raise ValueError("The fig parameter must be a Figure or dictionary")
    if hasattr(fig, "to_plotly_json"):
        return fig.to_plotly_json()
    if isinstance(fig, dict):
        return fig
    raise ValueError("The fig parameter must be a Figure or dictionary")
def _normalize_format(format):
    image_format = (format or "png").lower()
    if image_format not in _FORMATS:
        raise ValueError("Unsupported image format: %s" % image_format)
    return "jpeg" if image_format == "jpg" else image_format
def _executable():
    configured = os.environ.get("PLOTLY_ORCA_EXECUTABLE", "orca")
    if os.path.dirname(configured):
        found = configured if os.path.isfile(configured) else None
    else:
        found = shutil.which(configured)
    if not found:
        raise RuntimeError("The Orca executable could not be found. Install plotly-orca from the Plotly conda channel or set PLOTLY_ORCA_EXECUTABLE.")
    return found
def _free_port():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.bind(("127.0.0.1", 0))
    port = sock.getsockname()[1]
    sock.close()
    return port
def _terminate_locked():
    global _process, _port, _timer
    if _timer is not None:
        _timer.cancel()
        _timer = None
    process = _process
    _process = None
    _port = None
    if process is None:
        return
    try:
        wrapper = psutil.Process(process.pid)
        descendants = wrapper.children(recursive=True)
        for child in descendants:
            child.terminate()
        wrapper.terminate()
        _, alive = psutil.wait_procs(descendants + [wrapper], timeout=2)
        for item in alive:
            item.kill()
    except psutil.Error:
        pass
    try:
        process.wait(timeout=2)
    except Exception:
        try:
            process.kill()
        except Exception:
            pass
def _terminate():
    with _lock:
        _terminate_locked()
def _reset_timer_locked():
    global _timer
    if _timer is not None:
        _timer.cancel()
        _timer = None
    timeout = float(os.environ.get("PLOTLY_ORCA_TIMEOUT", "0"))
    if timeout > 0:
        _timer = threading.Timer(timeout, _terminate)
        _timer.daemon = True
        _timer.start()
def _ensure_server_locked():
    global _process, _port
    if _process is not None and _process.poll() is None:
        return
    _terminate_locked()
    _port = _free_port()
    _process = subprocess.Popen([_executable(), "serve", "--graph-only", "--port", str(_port)], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
def _post_locked(payload):
    _ensure_server_locked()
    url = "http://127.0.0.1:%d/" % _port
    deadline = time.time() + 9.0
    last_error = None
    body = json.dumps(payload, cls=PlotlyJSONEncoder)
    while time.time() < deadline:
        if _process.poll() is not None:
            stderr = _process.stderr.read().decode("utf-8", "replace")
            _terminate_locked()
            raise RuntimeError("Orca failed to start: %s" % stderr)
        try:
            response = requests.post(url, data=body, headers={"Content-Type": "application/json"}, timeout=2)
            response.raise_for_status()
            _reset_timer_locked()
            return response.content
        except requests.RequestException as error:
            last_error = error
            time.sleep(0.1)
    _terminate_locked()
    raise RuntimeError("Timed out waiting for Orca: %s" % last_error)
def to_image(fig, format=None, width=None, height=None, scale=None, validate=True):
    payload = {"figure": _figure_dict(fig, validate), "format": _normalize_format(format), "width": width, "height": height, "scale": scale}
    with _lock:
        return _post_locked(payload)
def write_image(fig, file, format=None, width=None, height=None, scale=None, validate=True):
    if format is None and isinstance(file, (str, bytes, os.PathLike)):
        extension = os.path.splitext(os.fspath(file))[1].lower().lstrip(".")
        format = extension or None
    image = to_image(fig, format=format, width=width, height=height, scale=scale, validate=validate)
    if hasattr(file, "write"):
        file.write(image)
    else:
        with open(file, "wb") as stream:
            stream.write(image)
atexit.register(_terminate)
PY
