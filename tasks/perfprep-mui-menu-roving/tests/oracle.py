#!/usr/bin/env python3
import base64
import io
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
import tarfile
import time

ARCHIVE = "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"


def fail(message, detail=None):
    print(json.dumps({"verdict": "FAIL(correctness)", "message": message, "detail": detail}))
    raise SystemExit(2)


def run(command, cwd, env=None):
    completed = subprocess.run(command, cwd=cwd, env=env, text=True, capture_output=True)
    if completed.returncode != 0:
        fail("build or verifier setup failed", {"command": command, "stdout": completed.stdout[-4000:], "stderr": completed.stderr[-4000:]})
    return completed


def wait_for_port(port):
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.25):
                return
        except OSError:
            time.sleep(0.1)
    fail("production benchmark server did not start")


workspace = Path(os.environ.get("TASK_WORKSPACE", "/workspace"))
repo = Path(os.environ.get("REPO_ROOT", os.getcwd()))
if not (repo / "packages" / "mui-material").exists():
    repo = workspace / "material-ui"
if not (repo / "packages" / "mui-material").exists():
    fail("MUI repository not found", str(repo))

pnpm_path = shutil.which("pnpm")
if pnpm_path:
    pnpm = [pnpm_path]
elif (workspace / ".local" / "bin" / "pnpm").exists():
    pnpm = [str(workspace / ".local" / "bin" / "pnpm")]
else:
    pnpm = ["corepack", "pnpm"]

run(pnpm + ["--filter", "@mui/utils", "build"], repo)
run(pnpm + ["--filter", "@mui/material", "build"], repo)

oracle_dir = repo / ".harbor-oracle"
shutil.rmtree(oracle_dir, ignore_errors=True)
oracle_dir.mkdir()
with tarfile.open(fileobj=io.BytesIO(base64.b64decode(ARCHIVE)), mode="r:gz") as archive:
    archive.extractall(oracle_dir)

run(pnpm + ["exec", "vite", "build", str(oracle_dir), "--outDir", "dist"], repo)

with socket.socket() as port_socket:
    port_socket.bind(("127.0.0.1", 0))
    port = port_socket.getsockname()[1]
server = subprocess.Popen(
    pnpm + ["exec", "vite", "preview", str(oracle_dir), "--host", "127.0.0.1", "--port", str(port), "--strictPort"],
    cwd=repo,
    stdout=subprocess.DEVNULL,
    stderr=subprocess.DEVNULL,
)
try:
    wait_for_port(port)
    env = os.environ.copy()
    libroot = workspace / ".harbor-browser-libs" / "root"
    library_paths = [libroot / "usr/lib/x86_64-linux-gnu", libroot / "lib/x86_64-linux-gnu"]
    existing = env.get("LD_LIBRARY_PATH")
    env["LD_LIBRARY_PATH"] = ":".join([*(str(path) for path in library_paths), *([existing] if existing else [])])
    result = subprocess.run(
        ["node", str(oracle_dir / "driver.mjs"), f"http://127.0.0.1:{port}"],
        cwd=repo,
        env=env,
        text=True,
        capture_output=True,
    )
    output = result.stdout.strip().splitlines()
    if output:
        print(output[-1])
    else:
        fail("browser verifier produced no verdict", result.stderr[-4000:])
    raise SystemExit(result.returncode)
finally:
    server.terminate()
    try:
        server.wait(timeout=5)
    except subprocess.TimeoutExpired:
        server.kill()
