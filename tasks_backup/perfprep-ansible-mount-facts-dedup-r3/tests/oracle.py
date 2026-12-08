#!/usr/bin/env python3
from __future__ import annotations

import builtins
import contextlib
import importlib
import io
import json
import os
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any
from unittest.mock import patch

REPEAT_COUNT = 10_000
REQUIRED_MOUNT_KEYS = {"device", "mount", "fstype", "options", "uuid", "ansible_context"}


class TrackedFile:
    def __init__(self, wrapped: Any, counters: dict[str, int]) -> None:
        self._wrapped = wrapped
        self._counters = counters

    def read(self, *args: Any, **kwargs: Any) -> Any:
        self._counters["source_reads"] += 1
        return self._wrapped.read(*args, **kwargs)

    def __enter__(self) -> "TrackedFile":
        self._wrapped.__enter__()
        return self

    def __exit__(self, *args: Any) -> Any:
        return self._wrapped.__exit__(*args)

    def __iter__(self) -> "TrackedFile":
        return self

    def __next__(self) -> Any:
        self._counters["source_reads"] += 1
        return next(self._wrapped)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._wrapped, name)


class InvocationError(RuntimeError):
    pass


def _load_return_docs(repo: Path) -> str:
    sys.path.insert(0, str(repo / "lib"))
    try:
        module = importlib.import_module("ansible.modules.mount_facts")
        return module.RETURN
    finally:
        sys.path.pop(0)


def _invoke_module_once(repo: Path, source: Path, repeat_count: int, include_mount: bool) -> tuple[dict[str, Any], dict[str, int]]:
    module_path = repo / "lib" / "ansible" / "modules" / "mount_facts.py"
    params = {
        "sources": [str(source)] * repeat_count,
        "mount_binary": None,
        "devices": ["*"] if include_mount else ["does-not-match"],
        "fstypes": ["*"],
        "timeout": None,
        "on_timeout": "error",
    }
    request = json.dumps({"ANSIBLE_MODULE_ARGS": params}).encode()
    stdin = io.TextIOWrapper(io.BytesIO(request), encoding="utf-8")
    stdout = io.StringIO()
    stderr = io.StringIO()
    counters = {"source_opens": 0, "source_reads": 0}
    real_open = builtins.open
    expected_path = os.path.realpath(source)

    def tracking_open(file: Any, *args: Any, **kwargs: Any) -> Any:
        opened = real_open(file, *args, **kwargs)
        try:
            is_source = os.path.realpath(os.fspath(file)) == expected_path
        except TypeError:
            is_source = False
        if not is_source:
            return opened
        counters["source_opens"] += 1
        return TrackedFile(opened, counters)

    sys.path.insert(0, str(repo / "lib"))
    try:
        with patch.object(builtins, "open", tracking_open), contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr), patch.object(sys, "stdin", stdin), patch.object(sys, "argv", [str(module_path)]):
            try:
                runpy.run_path(str(module_path), run_name="__main__")
            except SystemExit as exc:
                if exc.code not in (None, 0):
                    raise InvocationError(f"module exited with {exc.code}: {stdout.getvalue()} {stderr.getvalue()}") from exc
    finally:
        sys.path.pop(0)

    output = stdout.getvalue().strip()
    if not output:
        raise InvocationError(f"module produced no JSON; stderr={stderr.getvalue()!r}")
    try:
        return json.loads(output), counters
    except json.JSONDecodeError as exc:
        raise InvocationError(f"invalid module JSON: {output!r}; stderr={stderr.getvalue()!r}") from exc


def _invoke_module(repo: Path, source: Path, repeat_count: int, include_mount: bool) -> tuple[dict[str, Any], dict[str, int]]:
    child_env = os.environ.copy()
    child_env["PATH"] = ""
    completed = subprocess.run(
        [sys.executable, str(Path(__file__).resolve()), "--invoke", str(repo), str(source), str(repeat_count), json.dumps(include_mount)],
        text=True,
        capture_output=True,
        check=False,
        env=child_env,
    )
    if completed.returncode != 0:
        raise InvocationError(f"isolated invocation failed: {completed.stdout} {completed.stderr}")
    payload = json.loads(completed.stdout)
    return payload["result"], payload["counters"]


def _facts(result: dict[str, Any]) -> dict[str, Any]:
    try:
        return result["ansible_facts"]["extended_mounts"]
    except (KeyError, TypeError) as exc:
        raise AssertionError("missing ansible_facts.extended_mounts") from exc


def _assert_documentation(repo: Path) -> None:
    docs = _load_return_docs(repo)
    # The flattened schema may be documented either via a `sample:` example block
    # or via a structured `contains:` schema (both are valid Ansible RETURN forms
    # and the instruction only asks that the schema be documented). Accept either:
    # require that the new extended_mounts + ansible_context schema is present, that
    # the old nested `info` mount structure is gone, and that the metadata is updated.
    if "extended_mounts:" not in docs:
        raise AssertionError("RETURN must document extended_mounts entries")
    if "ansible_context:" not in docs:
        raise AssertionError("RETURN must document the ansible_context fields")
    if "\n          info:" in docs:
        raise AssertionError("RETURN still documents nested mount info")
    if "    returned: on success" not in docs:
        raise AssertionError("RETURN metadata was not updated for the flattened result")


def _assert_flat_mount(facts: dict[str, Any], source: Path) -> None:
    if set(facts) != {"/tmp"}:
        raise AssertionError(f"expected one /tmp mount, got {sorted(facts)}")
    mount = facts["/tmp"]
    if not isinstance(mount, dict):
        raise AssertionError("mount entry is not a dictionary")
    if "info" in mount or not REQUIRED_MOUNT_KEYS.issubset(mount):
        raise AssertionError(f"mount entry is not flat: keys={sorted(mount)}")
    expected = {
        "device": "bench-device",
        "mount": "/tmp",
        "fstype": "ext4",
        "options": "defaults",
        "uuid": "N/A",
    }
    for key, value in expected.items():
        if mount.get(key) != value:
            raise AssertionError(f"unexpected {key}: {mount.get(key)!r}")
    context = mount["ansible_context"]
    if context.get("source") != str(source) or context.get("source_data") != "bench-device /tmp ext4 defaults 0 0":
        raise AssertionError(f"unexpected ansible_context: {context!r}")


def main() -> int:
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("REPO_DIR", "/workspace/ansible")).resolve()
    verdict = "FAIL(correctness)"
    metric: dict[str, Any] = {}
    try:
        if not (repo / "lib" / "ansible" / "modules" / "mount_facts.py").is_file():
            raise AssertionError(f"Ansible checkout not found at {repo}")
        _assert_documentation(repo)
        with tempfile.TemporaryDirectory(prefix="mount-facts-oracle-") as temp_dir:
            source = Path(temp_dir) / "fstab"
            source.write_text("bench-device /tmp ext4 defaults 0 0\n", encoding="utf-8")
            functional_result, _ = _invoke_module(repo, source, 1, True)
            duplicate_result, _ = _invoke_module(repo, source, 2, True)
            functional_facts = _facts(functional_result)
            duplicate_facts = _facts(duplicate_result)
            _assert_flat_mount(functional_facts, source)
            _assert_flat_mount(duplicate_facts, source)
            if duplicate_facts != functional_facts:
                raise AssertionError("repeated sources changed the returned mount facts")
            single_result, single_counts = _invoke_module(repo, source, 1, False)
            repeated_result, repeated_counts = _invoke_module(repo, source, REPEAT_COUNT, False)
            single_facts = _facts(single_result)
            repeated_facts = _facts(repeated_result)
            if single_facts or repeated_facts or repeated_facts != single_facts:
                raise AssertionError("device filtering changed under the repeated-source workload")
            metric = {
                "repeat_count": REPEAT_COUNT,
                "single_source_opens": single_counts["source_opens"],
                "single_source_reads": single_counts["source_reads"],
                "repeated_source_opens": repeated_counts["source_opens"],
                "repeated_source_reads": repeated_counts["source_reads"],
                "avoided_opens": REPEAT_COUNT - repeated_counts["source_opens"],
                "avoided_reads": REPEAT_COUNT - repeated_counts["source_reads"],
            }
            if single_counts != {"source_opens": 1, "source_reads": 1}:
                raise AssertionError(f"single-source control did not consume the file once: {single_counts}")
            if repeated_counts == {"source_opens": 1, "source_reads": 1}:
                verdict = "PASS(efficient)"
                print(json.dumps({"verdict": verdict, "metric": metric}, sort_keys=True))
                return 0
            verdict = "FAIL(regressed)"
            print(json.dumps({"verdict": verdict, "metric": metric}, sort_keys=True))
            return 1
    except Exception as exc:
        print(json.dumps({"verdict": verdict, "metric": metric, "error": f"{type(exc).__name__}: {exc}"}, sort_keys=True))
        return 1


if __name__ == "__main__":
    if len(sys.argv) == 6 and sys.argv[1] == "--invoke":
        invocation_result, invocation_counters = _invoke_module_once(Path(sys.argv[2]), Path(sys.argv[3]), int(sys.argv[4]), json.loads(sys.argv[5]))
        print(json.dumps({"result": invocation_result, "counters": invocation_counters}))
        raise SystemExit(0)
    raise SystemExit(main())
