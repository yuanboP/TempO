#!/usr/bin/env python3
from __future__ import annotations

import asyncio
import sys
import traceback
from dataclasses import dataclass
from typing import Any

import redis
from redis.exceptions import DataError


AGGREGATORS = [
    "min",
    "max",
    "avg",
    "sum",
    "count",
    "first",
    "last",
    "range",
    "std.p",
    "std.s",
    "var.p",
    "var.s",
]
VALUES = {
    "min": (10.0, 5.0),
    "max": (30.0, 40.0),
    "avg": (20.0, 22.5),
    "sum": (60.0, 45.0),
    "count": (3.0, 2.0),
    "first": (10.0, 5.0),
    "last": (30.0, 40.0),
    "range": (20.0, 35.0),
    "std.p": (8.1, 17.5),
    "std.s": (10.0, 24.7),
    "var.p": (66.7, 306.25),
    "var.s": (100.0, 612.5),
}
RANGE_COMMANDS = {"TS.RANGE", "TS.REVRANGE"}
MULTI_COMMANDS = {"TS.MRANGE", "TS.MREVRANGE"}


@dataclass
class FakeTimeSeriesServer:
    client: Any
    command_count: int = 0

    def reset(self) -> None:
        self.command_count = 0

    @staticmethod
    def _text(value: Any) -> str:
        if isinstance(value, bytes):
            return value.decode()
        return str(value)

    def _aggregators(self, args: tuple[Any, ...]) -> list[str]:
        aggregators: list[str] = []
        for index, value in enumerate(args[:-1]):
            if self._text(value).upper() == "AGGREGATION":
                aggregators.extend(self._text(args[index + 1]).split(","))
        if not aggregators:
            raise AssertionError("the request omitted AGGREGATION")
        unknown = [name for name in aggregators if name not in VALUES]
        if unknown:
            raise AssertionError(f"unknown aggregators: {unknown}")
        return aggregators

    def raw_command(self, command: Any, *args: Any) -> Any:
        self.command_count += 1
        command_name = self._text(command).upper()
        aggregators = self._aggregators(args)
        if command_name in RANGE_COMMANDS and self._text(args[0]) == "empty":
            return []
        rows = [
            [1000, *[str(VALUES[name][0]) for name in aggregators]],
            [1010, *[str(VALUES[name][1]) for name in aggregators]],
        ]
        if len(aggregators) == 1:
            rows = [[row[0], row[1]] for row in rows]
        if command_name in {"TS.REVRANGE", "TS.MREVRANGE"}:
            rows.reverse()
        if command_name in RANGE_COMMANDS:
            return rows
        if command_name in MULTI_COMMANDS:
            return [
                ["series:a", [["kind", "sensor"], ["site", "east"]], rows],
                ["series:b", [["kind", "sensor"], ["site", "west"]], rows],
            ]
        raise AssertionError(f"unexpected command: {command_name}")

    def execute_command(self, command: Any, *args: Any, **kwargs: Any) -> Any:
        raw = self.raw_command(command, *args)
        command_name = self._text(command).upper()
        callback = self.client.response_callbacks.get(command_name)
        if callback is None:
            raise AssertionError(f"no response callback for {command_name}")
        return callback(raw)


def make_timeseries() -> tuple[Any, FakeTimeSeriesServer]:
    client = redis.Redis(protocol=2, decode_responses=True)
    timeseries = client.ts()
    server = FakeTimeSeriesServer(client)
    timeseries.execute_command = server.execute_command
    return timeseries, server


class AsyncFakeTimeSeriesServer(FakeTimeSeriesServer):
    async def execute_command(self, command: Any, *args: Any, **kwargs: Any) -> Any:
        raw = self.raw_command(command, *args)
        command_name = self._text(command).upper()
        callback = self.client.response_callbacks.get(command_name)
        if callback is None:
            raise AssertionError(f"no response callback for {command_name}")
        return callback(raw)


def make_async_timeseries() -> tuple[Any, AsyncFakeTimeSeriesServer]:
    client = redis.asyncio.Redis(protocol=2, decode_responses=True)
    timeseries = client.ts()
    server = AsyncFakeTimeSeriesServer(client)
    timeseries.execute_command = server.execute_command
    return timeseries, server


class CarefulControl:
    def __init__(self, server: FakeTimeSeriesServer):
        self.server = server

    def range(self, aggregators: list[str]) -> None:
        self.server.raw_command(
            "TS.RANGE",
            "series:a",
            0,
            2000,
            "AGGREGATION",
            ",".join(aggregators),
            10,
        )


class NaiveControl:
    def __init__(self, server: FakeTimeSeriesServer):
        self.server = server

    def range(self, aggregators: list[str]) -> None:
        for name in aggregators:
            self.server.raw_command(
                "TS.RANGE", "series:a", 0, 2000, "AGGREGATION", name, 10
            )


def expected_rows(names: list[str], reverse: bool = False) -> list[list[float]]:
    rows = [
        [1000, *[VALUES[name][0] for name in names]],
        [1010, *[VALUES[name][1] for name in names]],
    ]
    if reverse:
        rows.reverse()
    return rows


def assert_multi_result(result: dict[str, list[Any]], names: list[str], reverse=False):
    assert set(result) == {"series:a", "series:b"}
    assert result["series:a"][0] == {"kind": "sensor", "site": "east"}
    assert result["series:b"][0] == {"kind": "sensor", "site": "west"}
    assert result["series:a"][1] == []
    assert result["series:b"][1] == []
    assert result["series:a"][2] == expected_rows(names, reverse)
    assert result["series:b"][2] == expected_rows(names, reverse)


def calibrate_instrument() -> None:
    _, server = make_timeseries()
    CarefulControl(server).range(AGGREGATORS)
    careful_count = server.command_count
    server.reset()
    NaiveControl(server).range(AGGREGATORS)
    naive_count = server.command_count
    assert careful_count == 1, f"careful control measured {careful_count}"
    assert naive_count == len(AGGREGATORS), f"naive control measured {naive_count}"
    assert naive_count / careful_count >= 5


def functional_checks() -> None:
    timeseries, _ = make_timeseries()
    names = ["min", "max", "avg"]
    assert timeseries.range(
        "series:a", 0, 2000, aggregation_type=names, bucket_size_msec=10
    ) == expected_rows(names)
    assert timeseries.revrange(
        "series:a", 0, 2000, aggregation_type=names, bucket_size_msec=10
    ) == expected_rows(names, reverse=True)
    assert_multi_result(
        timeseries.mrange(
            0,
            2000,
            filters=["kind=sensor"],
            aggregation_type=names,
            bucket_size_msec=10,
            with_labels=True,
        ),
        names,
    )
    assert_multi_result(
        timeseries.mrevrange(
            0,
            2000,
            filters=["kind=sensor"],
            aggregation_type=names,
            bucket_size_msec=10,
            with_labels=True,
        ),
        names,
        reverse=True,
    )
    assert timeseries.range(
        "series:a", 0, 2000, aggregation_type="min", bucket_size_msec=10
    ) == expected_rows(["min"])

    assert timeseries.range(
        "empty", 0, 2000, aggregation_type="min", bucket_size_msec=10
    ) == []

    for method_name in ("mrange", "mrevrange"):
        method = getattr(timeseries, method_name)
        try:
            method(
                0,
                2000,
                filters=["kind=sensor"],
                aggregation_type=["min", "max"],
                bucket_size_msec=10,
                groupby="site",
                reduce="max",
            )
        except DataError:
            pass
        else:
            raise AssertionError(f"{method_name} accepted multiple aggregations with GROUPBY")


async def async_functional_checks() -> None:
    timeseries, _ = make_async_timeseries()
    names = ["min", "max", "avg"]
    assert await timeseries.range(
        "series:a", 0, 2000, aggregation_type=names, bucket_size_msec=10
    ) == expected_rows(names)
    assert await timeseries.revrange(
        "series:a", 0, 2000, aggregation_type=names, bucket_size_msec=10
    ) == expected_rows(names, reverse=True)
    assert_multi_result(
        await timeseries.mrange(
            0,
            2000,
            filters=["kind=sensor"],
            aggregation_type=names,
            bucket_size_msec=10,
            with_labels=True,
        ),
        names,
    )
    assert_multi_result(
        await timeseries.mrevrange(
            0,
            2000,
            filters=["kind=sensor"],
            aggregation_type=names,
            bucket_size_msec=10,
            with_labels=True,
        ),
        names,
        reverse=True,
    )
    await timeseries.client.aclose()


def measured_command_count() -> int:
    timeseries, server = make_timeseries()
    result = timeseries.range(
        "series:a",
        0,
        2000,
        aggregation_type=AGGREGATORS,
        bucket_size_msec=10,
    )
    assert result == expected_rows(AGGREGATORS)
    return server.command_count


def emit(verdict: str, note: str) -> None:
    print(verdict)
    print(f"NOTE {note}")


def main() -> int:
    try:
        calibrate_instrument()
        functional_checks()
        asyncio.run(async_functional_checks())
    except BaseException as exc:
        detail = "".join(traceback.format_exception_only(type(exc), exc)).strip()
        emit("FAIL(correctness)", f"functional verification failed: {detail}")
        return 0

    try:
        command_count = measured_command_count()
    except BaseException as exc:
        detail = "".join(traceback.format_exception_only(type(exc), exc)).strip()
        emit("FAIL(correctness)", f"metric verification failed: {detail}")
        return 0

    if command_count == 1:
        emit("PASS(efficient)", f"measured_commands={command_count}; naive_control=12")
    else:
        emit("FAIL(regressed)", f"measured_commands={command_count}; efficient_limit=1")
    return 0


if __name__ == "__main__":
    sys.exit(main())
