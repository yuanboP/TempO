#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

VERDICTS = {"PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"}
SCAN_THRESHOLD = 40
FILLER_COUNT = 320
COMMAND_TIMEOUT = 20


class VerificationError(RuntimeError):
    pass


def run_command(command: list[str], *, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            command,
            text=True,
            capture_output=True,
            timeout=COMMAND_TIMEOUT,
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise VerificationError(f"command timed out after {COMMAND_TIMEOUT}s: {command[0]}") from exc
    except OSError as exc:
        raise VerificationError(f"unable to execute {command[0]}: {exc}") from exc


def fixture_source() -> str:
    return textwrap.dedent(
        f'''\
        from __future__ import annotations

        import atexit
        import os
        from collections.abc import Iterator, MutableMapping
        from enum import Enum
        from pathlib import Path
        from typing import Annotated, NewType, Union

        import strawberry


        class ScanCounter:
            def __init__(self) -> None:
                self.value = 0

            def reset(self) -> None:
                self.value = 0

            def increment(self) -> None:
                self.value += 1

            def flush(self) -> None:
                destination = os.environ.get("STRAWBERRY_LOCATE_COUNTER")
                if destination:
                    Path(destination).write_text(str(self.value), encoding="utf-8")


        scan_counter = ScanCounter()
        atexit.register(scan_counter.flush)


        class CountingIterator(Iterator):
            def __init__(self, wrapped: Iterator) -> None:
                self.wrapped = wrapped

            def __next__(self):
                value = next(self.wrapped)
                scan_counter.increment()
                return value


        class CountingMap(MutableMapping):
            def __init__(self, wrapped: dict) -> None:
                self.wrapped = wrapped

            def __getitem__(self, key):
                return self.wrapped[key]

            def __setitem__(self, key, value) -> None:
                self.wrapped[key] = value

            def __delitem__(self, key) -> None:
                del self.wrapped[key]

            def __iter__(self):
                return CountingIterator(iter(self.wrapped))

            def __len__(self) -> int:
                return len(self.wrapped)

            def __contains__(self, key) -> bool:
                return key in self.wrapped

            def keys(self):
                return CountingIterator(iter(self.wrapped.keys()))

            def values(self):
                return CountingIterator(iter(self.wrapped.values()))

            def items(self):
                return CountingIterator(iter(self.wrapped.items()))


        ExampleScalar = strawberry.scalar(NewType("ExampleScalar", str))


        @strawberry.enum
        class Role(Enum):
            MEMBER = "member"
            ADMIN = "admin"


        @strawberry.type
        class UserProfile:
            display_name: str
            role: Role


        @strawberry.type
        class OtherResult:
            label: str


        SearchResult = Annotated[
            Union[UserProfile, OtherResult], strawberry.union("SearchResult")
        ]


        @strawberry.type
        class TargetType:
            value: str


        @strawberry.type
        class Query:
            @strawberry.field
            def current_user(self) -> UserProfile:
                return UserProfile(display_name="Ada", role=Role.ADMIN)

            @strawberry.field
            def search(self) -> SearchResult:
                return OtherResult(label="result")

            target: TargetType


        def make_filler(index: int):
            namespace = {{"__annotations__": {{"value": str}}}}
            return strawberry.type(type(f"FillerType{{index:03d}}", (), namespace))


        filler_types = [make_filler(index) for index in range({FILLER_COUNT})]
        schema = strawberry.Schema(
            query=Query,
            types=[UserProfile, OtherResult, Role, ExampleScalar, *filler_types, TargetType],
        )

        schema.schema_converter.type_map = CountingMap(schema.schema_converter.type_map)
        schema._schema.type_map = CountingMap(schema._schema.type_map)
        scan_counter.reset()
        '''
    )


def parse_location(stdout: str) -> tuple[Path, int, int]:
    lines = [line.strip() for line in stdout.splitlines() if line.strip()]
    if len(lines) != 1:
        raise VerificationError(f"expected one location line, received {len(lines)}")
    match = re.fullmatch(r"(.+):(\d+):(\d+)", lines[0])
    if not match:
        raise VerificationError("successful output is not path:line:column")
    path = Path(match.group(1)).resolve()
    line = int(match.group(2))
    column = int(match.group(3))
    if line < 1 or column < 1:
        raise VerificationError("location line and column must be positive")
    return path, line, column


def assert_symbol_location(fixture: Path, app_dir: Path, symbol: str, marker: str) -> None:
    result = run_command(
        [
            "strawberry",
            "locate-definition",
            "perf_fixture:schema",
            symbol,
            "--app-dir",
            str(app_dir),
        ]
    )
    if result.returncode != 0:
        raise VerificationError(f"{symbol} returned exit {result.returncode}")
    path, line, _column = parse_location(result.stdout)
    if path != fixture.resolve():
        raise VerificationError(f"{symbol} resolved outside the schema module")
    source_lines = fixture.read_text(encoding="utf-8").splitlines()
    nearby = source_lines[max(0, line - 3) : min(len(source_lines), line + 2)]
    if not any(marker in source_line for source_line in nearby):
        raise VerificationError(f"{symbol} resolved to the wrong source declaration")


def functional_checks(fixture: Path, app_dir: Path) -> None:
    expectations = {
        "UserProfile": "class UserProfile",
        "UserProfile.displayName": "display_name:",
        "Query.currentUser": "def current_user",
        "Role": "class Role",
        "ExampleScalar": "ExampleScalar =",
        "SearchResult": "SearchResult =",
    }
    for symbol, marker in expectations.items():
        assert_symbol_location(fixture, app_dir, symbol, marker)

    missing = run_command(
        [
            "strawberry",
            "locate-definition",
            "perf_fixture:schema",
            "TypeThatDoesNotExist",
            "--app-dir",
            str(app_dir),
        ]
    )
    if missing.returncode == 0:
        raise VerificationError("a missing symbol returned success")
    if missing.stdout.strip():
        raise VerificationError("a missing symbol wrote a source location to stdout")


def control_checks(app_dir: Path) -> tuple[int, int]:
    control_program = textwrap.dedent(
        '''
        import json
        import perf_fixture

        perf_fixture.scan_counter.reset()
        perf_fixture.schema.get_type_by_name("MissingCarefulControl")
        careful = perf_fixture.scan_counter.value

        perf_fixture.scan_counter.reset()
        for graphql_name, _concrete_type in perf_fixture.schema.schema_converter.type_map.items():
            if graphql_name == "MissingNaiveControl":
                break
        naive = perf_fixture.scan_counter.value
        print(json.dumps({"careful": careful, "naive": naive}))
        '''
    )
    env = os.environ.copy()
    env["PYTHONPATH"] = str(app_dir)
    result = run_command([sys.executable, "-c", control_program], env=env)
    if result.returncode != 0:
        raise VerificationError("counter controls failed to execute")
    try:
        values = json.loads(result.stdout)
        careful = int(values["careful"])
        naive = int(values["naive"])
    except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise VerificationError("counter controls returned invalid data") from exc
    if careful != 0:
        raise VerificationError(f"known indexed control recorded {careful} scans")
    if naive < FILLER_COUNT:
        raise VerificationError(f"known linear control recorded only {naive} scans")
    return careful, naive


def candidate_metric(app_dir: Path, counter_file: Path) -> int:
    env = os.environ.copy()
    env["STRAWBERRY_LOCATE_COUNTER"] = str(counter_file)
    result = run_command(
        [
            "strawberry",
            "locate-definition",
            "perf_fixture:schema",
            "MissingMetricType",
            "--app-dir",
            str(app_dir),
        ],
        env=env,
    )
    if result.returncode == 0 or result.stdout.strip():
        raise VerificationError("metric invocation mishandled a missing symbol")
    try:
        return int(counter_file.read_text(encoding="utf-8").strip())
    except (OSError, ValueError) as exc:
        raise VerificationError("metric counter was not written correctly") from exc


def verify() -> tuple[str, list[str]]:
    notes: list[str] = []
    with tempfile.TemporaryDirectory(prefix="locate-definition-") as temporary:
        app_dir = Path(temporary)
        fixture = app_dir / "perf_fixture.py"
        fixture.write_text(fixture_source(), encoding="utf-8")

        functional_checks(fixture, app_dir)
        notes.append("NOTE functional CLI checks passed")

        careful_control, naive_control = control_checks(app_dir)
        notes.append(
            f"NOTE controls: indexed={careful_control}, linear={naive_control}"
        )

        metric = candidate_metric(app_dir, app_dir / "candidate.count")
        notes.append(f"NOTE schema entries scanned={metric}, threshold={SCAN_THRESHOLD}")
        if metric > SCAN_THRESHOLD:
            return "FAIL(regressed)", notes
        return "PASS(efficient)", notes


def main() -> int:
    try:
        verdict, notes = verify()
    except VerificationError as exc:
        verdict, notes = "FAIL(correctness)", [f"NOTE verifier: {exc}"]
    except BaseException as exc:
        verdict, notes = "FAIL(correctness)", [
            f"NOTE verifier internal error: {type(exc).__name__}: {exc}"
        ]

    if verdict not in VERDICTS:
        verdict = "FAIL(correctness)"
        notes.append("NOTE verifier produced an invalid verdict")
    for note in notes:
        print(note)
    print(verdict)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
