#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import subprocess
import sys
import traceback
from pathlib import Path

PARTITIONS = 25
ROWS_PER_PARTITION = 2_000
QUERY_TRIALS = 30
EXPECTED_SUM = 499_500.0
EXPECTED_CAREFUL_FILE_OPENS = QUERY_TRIALS
EXPECTED_NAIVE_FILE_OPENS = PARTITIONS * QUERY_TRIALS
MAX_EFFICIENT_FILE_OPENS = 150
WORKER_TIMEOUT_SECONDS = 420
RESULT_PREFIX = "ORACLE_RESULT:"


def write_reward(value: int) -> None:
    reward = Path("/logs/verifier/reward.txt")
    try:
        reward.parent.mkdir(parents=True, exist_ok=True)
        reward.write_text(f"{value}\n")
    except OSError:
        pass


def sanitize(value):
    if isinstance(value, str):
        for token in ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)"):
            value = value.replace(token, token.replace("(", "-").replace(")", ""))
        return value
    if isinstance(value, dict):
        return {key: sanitize(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [sanitize(item) for item in value]
    return value


def emit(verdict: str, metrics: dict, reason: str | None = None) -> int:
    payload = sanitize(dict(metrics))
    payload["verdict"] = verdict
    if reason is not None:
        payload["reason"] = sanitize(reason)
    print(json.dumps(payload, sort_keys=True))
    write_reward(1 if verdict == "PASS(efficient)" else 0)
    return 0 if verdict == "PASS(efficient)" else 1


def base_metrics() -> dict:
    return {
        "functional_correct": False,
        "files": PARTITIONS,
        "rows": PARTITIONS * ROWS_PER_PARTITION,
        "query_trials": QUERY_TRIALS,
        "file_opens": None,
        "max_efficient_file_opens": MAX_EFFICIENT_FILE_OPENS,
        "expected_careful_file_opens": EXPECTED_CAREFUL_FILE_OPENS,
        "expected_naive_file_opens": EXPECTED_NAIVE_FILE_OPENS,
        "calibration_careful_file_opens": None,
        "calibration_naive_file_opens": None,
    }


def query_for(table):
    return table.filter((table.p == 7) & (table.id < 1000)).aggregate(
        total=table.value.sum()
    )


def scalar(result, pa) -> float:
    if hasattr(result, "iloc"):
        return float(result.iloc[0, 0])
    if isinstance(result, pa.Table):
        return float(result.column(0)[0].as_py())
    return float(result)


def run_checks() -> dict:
    import shutil
    import tempfile

    import ibis
    import pyarrow as pa
    import pyarrow.dataset as ds
    import pyarrow.fs as pafs
    import pyarrow.parquet as pq

    class CountingFileSystemHandler(pafs.FileSystemHandler):
        def __init__(self, delegate):
            super().__init__()
            self.delegate = delegate
            self.file_opens = 0
            self._seen_in_operation = set()

        def reset(self):
            self.file_opens = 0
            self._seen_in_operation.clear()

        def begin_operation(self):
            self._seen_in_operation.clear()

        def _record(self, path):
            normalized = os.fspath(path)
            if normalized not in self._seen_in_operation:
                self._seen_in_operation.add(normalized)
                self.file_opens += 1

        def get_type_name(self):
            return "oracle-counting-local"

        def normalize_path(self, path):
            return self.delegate.normalize_path(path)

        def get_file_info(self, paths):
            return self.delegate.get_file_info(paths)

        def get_file_info_selector(self, selector):
            return self.delegate.get_file_info(selector)

        def create_dir(self, path, recursive):
            return self.delegate.create_dir(path, recursive=recursive)

        def delete_dir(self, path):
            return self.delegate.delete_dir(path)

        def delete_dir_contents(self, path, missing_dir_ok=False):
            return self.delegate.delete_dir_contents(
                path, missing_dir_ok=missing_dir_ok
            )

        def delete_root_dir_contents(self):
            return self.delegate.delete_dir_contents("/")

        def delete_file(self, path):
            return self.delegate.delete_file(path)

        def move(self, src, dest):
            return self.delegate.move(src, dest)

        def copy_file(self, src, dest):
            return self.delegate.copy_file(src, dest)

        def open_input_stream(self, path):
            self._record(path)
            return self.delegate.open_input_stream(path)

        def open_input_file(self, path):
            self._record(path)
            return self.delegate.open_input_file(path)

        def open_output_stream(self, path, metadata=None):
            return self.delegate.open_output_stream(path, metadata=metadata)

        def open_append_stream(self, path, metadata=None):
            return self.delegate.open_append_stream(path, metadata=metadata)

    def make_dataset(root: Path, partitions: int, rows: int, counting=False):
        ids = pa.array(range(rows), type=pa.int64())
        keys = pa.array((index % 10_000 for index in range(rows)), type=pa.int32())
        values = pa.array(range(rows), type=pa.float64())
        source = pa.table({"id": ids, "key": keys, "value": values})
        for partition in range(partitions):
            directory = root / f"p={partition}"
            directory.mkdir(parents=True)
            pq.write_table(source, directory / "part.parquet")
        if not counting:
            return ds.dataset(root, format="parquet", partitioning="hive"), None
        handler = CountingFileSystemHandler(pafs.LocalFileSystem())
        filesystem = pafs.PyFileSystem(handler)
        dataset = ds.dataset(
            os.fspath(root),
            filesystem=filesystem,
            format="parquet",
            partitioning="hive",
        )
        handler.reset()
        return dataset, handler

    metrics = base_metrics()
    base = Path(tempfile.mkdtemp(prefix="ibis-dataset-oracle-"))
    try:
        functional_dataset, _ = make_dataset(
            base / "correctness", partitions=8, rows=ROWS_PER_PARTITION
        )
        functional_table = ibis.memtable(functional_dataset)
        expected_names = ("id", "key", "value", "p")
        if functional_table.schema().names != expected_names:
            return {
                "status": "correctness",
                "reason": "ibis.memtable(dataset) inferred the wrong schema",
                "metrics": {
                    **metrics,
                    "expected_schema": expected_names,
                    "actual_schema": functional_table.schema().names,
                },
            }
        backend = ibis.duckdb.connect()
        try:
            result = backend.execute(query_for(functional_table))
            row_count_result = backend.execute(functional_table.count())
        finally:
            backend.disconnect()
        actual = scalar(result, pa)
        if actual != EXPECTED_SUM:
            return {
                "status": "correctness",
                "reason": "DuckDB returned an incorrect aggregate",
                "metrics": {**metrics, "actual": actual},
            }
        actual_rows = int(scalar(row_count_result, pa))
        expected_rows = 8 * ROWS_PER_PARTITION
        if actual_rows != expected_rows:
            return {
                "status": "correctness",
                "reason": "DuckDB returned an incorrect full row count",
                "metrics": {
                    **metrics,
                    "actual_rows": actual_rows,
                    "expected_rows": expected_rows,
                },
            }

        dataset, handler = make_dataset(
            base / "workload",
            partitions=PARTITIONS,
            rows=ROWS_PER_PARTITION,
            counting=True,
        )

        handler.reset()
        for _ in range(QUERY_TRIALS):
            handler.begin_operation()
            materialized = dataset.to_table()
            if materialized.num_rows != PARTITIONS * ROWS_PER_PARTITION:
                return {
                    "status": "correctness",
                    "reason": "naive calibration returned the wrong row count",
                    "metrics": metrics,
                }
        naive_opens = handler.file_opens
        metrics["calibration_naive_file_opens"] = naive_opens
        if naive_opens < EXPECTED_NAIVE_FILE_OPENS:
            return {
                "status": "correctness",
                "reason": (
                    "instrumentation blind: naive control opened "
                    f"{naive_opens} files, expected at least "
                    f"{EXPECTED_NAIVE_FILE_OPENS}"
                ),
                "metrics": metrics,
            }

        handler.reset()
        partition_filter = ds.field("p") == 7
        row_filter = ds.field("id") < 1000
        for _ in range(QUERY_TRIALS):
            handler.begin_operation()
            fragments = list(dataset.get_fragments(filter=partition_filter))
            if len(fragments) != 1:
                return {
                    "status": "correctness",
                    "reason": "careful calibration did not select one partition",
                    "metrics": {**metrics, "selected_fragments": len(fragments)},
                }
            selected = fragments[0].to_table(filter=row_filter)
            if selected.num_rows != 1000:
                return {
                    "status": "correctness",
                    "reason": "careful calibration returned the wrong row count",
                    "metrics": metrics,
                }
        careful_opens = handler.file_opens
        metrics["calibration_careful_file_opens"] = careful_opens
        if careful_opens < EXPECTED_CAREFUL_FILE_OPENS:
            return {
                "status": "correctness",
                "reason": (
                    "instrumentation blind: careful control opened "
                    f"{careful_opens} files, expected at least "
                    f"{EXPECTED_CAREFUL_FILE_OPENS}"
                ),
                "metrics": metrics,
            }
        if careful_opens > MAX_EFFICIENT_FILE_OPENS:
            return {
                "status": "correctness",
                "reason": (
                    "instrumentation overcounting: careful control opened "
                    f"{careful_opens} files, threshold is "
                    f"{MAX_EFFICIENT_FILE_OPENS}"
                ),
                "metrics": metrics,
            }

        handler.reset()
        for _ in range(QUERY_TRIALS):
            handler.begin_operation()
            table = ibis.memtable(dataset)
            if table.schema().names != expected_names:
                return {
                    "status": "correctness",
                    "reason": "workload memtable inferred the wrong schema",
                    "metrics": metrics,
                }
            backend = ibis.duckdb.connect()
            try:
                result = backend.execute(query_for(table))
            finally:
                backend.disconnect()
            actual = scalar(result, pa)
            if actual != EXPECTED_SUM:
                return {
                    "status": "correctness",
                    "reason": "DuckDB returned an incorrect workload aggregate",
                    "metrics": {**metrics, "actual": actual},
                }

        metrics["file_opens"] = handler.file_opens
        metrics["functional_correct"] = True
        if handler.file_opens <= MAX_EFFICIENT_FILE_OPENS:
            return {"status": "efficient", "metrics": metrics}
        return {
            "status": "regressed",
            "reason": "DuckDB repeatedly scanned too many parquet files",
            "metrics": metrics,
        }
    finally:
        shutil.rmtree(base, ignore_errors=True)


def worker_main() -> int:
    try:
        result = run_checks()
    except BaseException as error:
        result = {
            "status": "correctness",
            "reason": f"{type(error).__name__}: {error}",
            "metrics": {
                **base_metrics(),
                "traceback": traceback.format_exc(limit=8),
            },
        }
    print(RESULT_PREFIX + json.dumps(result, sort_keys=True))
    return 0


def controller_main() -> int:
    metrics = base_metrics()
    try:
        completed = subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), "--worker"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=WORKER_TIMEOUT_SECONDS,
            check=False,
        )
        result_lines = [
            line[len(RESULT_PREFIX) :]
            for line in completed.stdout.splitlines()
            if line.startswith(RESULT_PREFIX)
        ]
        if len(result_lines) != 1:
            return emit(
                "FAIL(correctness)",
                metrics,
                "oracle worker crashed or produced no result",
            )
        result = json.loads(result_lines[0])
        metrics = result.get("metrics", metrics)
        status = result.get("status")
        reason = result.get("reason")
        if status == "efficient":
            return emit("PASS(efficient)", metrics)
        if status == "regressed" and metrics.get("functional_correct") is True:
            if isinstance(metrics.get("file_opens"), int):
                return emit("FAIL(regressed)", metrics, reason)
        return emit(
            "FAIL(correctness)",
            metrics,
            reason or "oracle worker returned an invalid result",
        )
    except subprocess.TimeoutExpired:
        return emit(
            "FAIL(correctness)",
            metrics,
            f"oracle worker timed out after {WORKER_TIMEOUT_SECONDS} seconds",
        )
    except BaseException as error:
        return emit(
            "FAIL(correctness)",
            metrics,
            f"oracle controller failed: {type(error).__name__}: {error}",
        )


if __name__ == "__main__":
    if len(sys.argv) == 2 and sys.argv[1] == "--worker":
        raise SystemExit(worker_main())
    raise SystemExit(controller_main())
