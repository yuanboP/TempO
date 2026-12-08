#!/usr/bin/env python3
from __future__ import annotations

import gc
import json
import os
import resource
import shutil
import statistics
import tempfile
import time
from pathlib import Path

import ibis
import pyarrow as pa
import pyarrow.dataset as ds
import pyarrow.parquet as pq

PARTITIONS = 32
ROWS_PER_PARTITION = 500_000
CONVERSIONS = 6
MEASURED_DUCKDB_TRIALS = 5
EXPECTED_SUM = 499_500.0


def write_reward(value: int) -> None:
    reward = Path("/logs/verifier/reward.txt")
    try:
        reward.parent.mkdir(parents=True, exist_ok=True)
        reward.write_text(f"{value}\n")
    except OSError:
        pass


def fail(message: str, **metrics) -> None:
    print(
        json.dumps(
            {"verdict": "FAIL(regressed)", "reason": message, **metrics},
            sort_keys=True,
        )
    )
    write_reward(0)
    raise SystemExit(1)


def make_dataset(root: Path, partitions: int, rows: int) -> ds.Dataset:
    ids = pa.array(range(rows), type=pa.int64())
    keys = pa.array((index % 10_000 for index in range(rows)), type=pa.int32())
    values = pa.array(range(rows), type=pa.float64())
    table = pa.table({"id": ids, "key": keys, "value": values})
    for partition in range(partitions):
        directory = root / f"p={partition}"
        directory.mkdir(parents=True)
        pq.write_table(table, directory / "part.parquet")
    return ds.dataset(root, format="parquet", partitioning="hive")


def scalar(result) -> float:
    if hasattr(result, "iloc"):
        return float(result.iloc[0, 0])
    if isinstance(result, pa.Table):
        return float(result.column(0)[0].as_py())
    return float(result)


def query_for(table):
    return table.filter((table.p == 7) & (table.id < 1000)).aggregate(
        total=table.value.sum()
    )


def assert_correctness(root: Path) -> None:
    dataset = make_dataset(root, partitions=8, rows=2_000)
    table = ibis.memtable(dataset)
    expected_names = ("id", "key", "value", "p")
    if table.schema().names != expected_names:
        fail(
            "ibis.memtable(dataset) inferred the wrong schema",
            expected_schema=expected_names,
            actual_schema=table.schema().names,
        )
    backend = ibis.duckdb.connect()
    try:
        result = backend.execute(query_for(table))
    finally:
        backend.disconnect()
    if scalar(result) != EXPECTED_SUM:
        fail("DuckDB returned an incorrect aggregate", actual=scalar(result))


class CountingDataset:
    def __init__(self, dataset: ds.Dataset):
        self.dataset = dataset
        self.calls = 0

    def to_table(self):
        self.calls += 1
        return self.dataset.to_table()

    def __getattr__(self, name):
        return getattr(self.dataset, name)


class RegisterSpy:
    def __init__(self, connection):
        self.connection = connection
        self.registered = []

    def register(self, name, obj):
        self.registered.append((name, obj))
        return self.connection.register(name, obj)

    def __getattr__(self, name):
        return getattr(self.connection, name)


def conversion_metric(table, dataset: ds.Dataset):
    proxy = table.op().data
    counter = CountingDataset(dataset)
    proxy.obj = counter
    timings = []
    for _ in range(CONVERSIONS):
        started = time.perf_counter()
        converted = proxy.to_pyarrow(table.schema())
        timings.append(time.perf_counter() - started)
        if converted.num_rows != PARTITIONS * ROWS_PER_PARTITION:
            fail("conversion returned the wrong row count")
    return counter.calls, timings


def duckdb_trials(dataset: ds.Dataset):
    timings = []
    lazy_flags = []
    for trial in range(MEASURED_DUCKDB_TRIALS + 1):
        table = ibis.memtable(dataset)
        backend = ibis.duckdb.connect()
        spy = RegisterSpy(backend.con)
        backend.con = spy
        started = time.perf_counter()
        result = backend.execute(query_for(table))
        elapsed = time.perf_counter() - started
        if scalar(result) != EXPECTED_SUM:
            fail("DuckDB returned an incorrect full-workload aggregate")
        matching = [obj for name, obj in spy.registered if name == table.op().name]
        lazy_flags.append(bool(matching) and matching[-1] is dataset)
        if trial:
            timings.append(elapsed)
        backend.disconnect()
        gc.collect()
    return lazy_flags, timings


def main() -> None:
    os.environ.setdefault("PYTHONHASHSEED", "0")
    base = Path(tempfile.mkdtemp(prefix="ibis-dataset-oracle-"))
    try:
        assert_correctness(base / "correctness")
        dataset = make_dataset(
            base / "workload",
            partitions=PARTITIONS,
            rows=ROWS_PER_PARTITION,
        )
        table = ibis.memtable(dataset)
        calls, conversion_times = conversion_metric(table, dataset)
        lazy_flags, duckdb_times = duckdb_trials(dataset)
        metrics = {
            "functional_correct": True,
            "to_table_calls": calls,
            "conversion_seconds": [round(value, 6) for value in conversion_times],
            "duckdb_median_seconds": round(statistics.median(duckdb_times), 6),
            "duckdb_registered_dataset": all(lazy_flags),
            "duckdb_registration_trials": lazy_flags,
            "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "rows": PARTITIONS * ROWS_PER_PARTITION,
            "files": PARTITIONS,
        }
        if calls != 1:
            fail("repeated conversions rematerialized the Dataset", **metrics)
        if not all(lazy_flags):
            fail("DuckDB did not receive the original Dataset lazily", **metrics)
        print(json.dumps({"verdict": "PASS(efficient)", **metrics}, sort_keys=True))
        write_reward(1)
    finally:
        shutil.rmtree(base, ignore_errors=True)


if __name__ == "__main__":
    main()
