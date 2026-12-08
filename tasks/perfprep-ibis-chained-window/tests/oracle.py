#!/usr/bin/env python3
from __future__ import annotations

import json
import statistics
import time
import traceback
import warnings


def emit_failure(kind: str, detail: str) -> int:
    print(json.dumps({"functional": kind != "correctness", "detail": detail}, sort_keys=True))
    print(f"FAIL({kind})")
    return 1


def check_functionality(ibis, ExpressionError) -> None:
    import pandas as pd
    from pandas.testing import assert_frame_equal, assert_series_equal

    warnings.filterwarnings("ignore", message="Dialect duckdb.*")
    connection = ibis.duckdb.connect()
    data = pd.DataFrame(
        {
            "row_id": range(8),
            "value": [10, 20, 15, 5, 7, 11, 3, 13],
            "g0": [0, 0, 0, 0, 1, 1, 1, 1],
            "g1": [0, 1, 0, 1, 0, 1, 0, 1],
            "o0": [4, 3, 2, 1, 1, 2, 3, 4],
            "o1": [1, 2, 1, 2, 2, 1, 2, 1],
        }
    )
    table = connection.create_table("functional_t", obj=data, overwrite=True)

    def execute_value(expression):
        query = table.select("row_id", expression.name("result")).order_by("row_id")
        return connection.execute(query)["result"]

    actual = (
        table.value.percent_rank()
        .over(group_by=[table.g0], order_by=[table.o0])
        .over(group_by=[table.g1], order_by=[table.o1])
    )
    expected = ibis.percent_rank().over(
        group_by=[table.g0, table.g1],
        order_by=[table.value, table.o0, table.o1],
    ).resolve(table)
    assert_series_equal(
        execute_value(actual), execute_value(expected), check_names=False,
        obj="compatible partition and ordering merge",
    )

    old_boundary = table.value.sum().over(
        rows=(-2, 0), group_by=table.g0
    ).over(order_by=table.o0)
    expected_old_boundary = table.value.sum().over(
        rows=(-2, 0), group_by=table.g0, order_by=table.o0
    )
    assert_series_equal(
        execute_value(old_boundary), execute_value(expected_old_boundary),
        check_names=False, obj="existing frame boundaries",
    )

    new_boundary = table.value.sum().over(group_by=table.g0).over(
        rows=(-2, 0), order_by=table.o0
    )
    expected_new_boundary = table.value.sum().over(
        rows=(-2, 0), group_by=table.g0, order_by=table.o0
    )
    assert_series_equal(
        execute_value(new_boundary), execute_value(expected_new_boundary),
        check_names=False, obj="later frame boundaries",
    )

    grouped_actual = table.group_by(table.g0).order_by(table.o0).mutate(
        rank=table.value.percent_rank().over(group_by=table.g1)
    ).order_by("row_id")
    grouped_rank = ibis.percent_rank().over(
        group_by=[table.g1, table.g0], order_by=[table.value, table.o0]
    ).resolve(table)
    grouped_expected = table.mutate(rank=grouped_rank).order_by("row_id")
    assert_frame_equal(
        connection.execute(grouped_actual), connection.execute(grouped_expected),
        obj="grouped table windowization",
    )

    conflicts = [
        (table.value.sum().over(rows=(-2, 0)), {"rows": (-3, 0)}, "start"),
        (table.value.sum().over(rows=(-2, 0)), {"rows": (-2, 1)}, "end"),
    ]
    for expression, later_window, boundary in conflicts:
        try:
            expression.over(**later_window)
        except ExpressionError as exc:
            message = str(exc)
            assert "conflict" in message.lower() and boundary in message.lower(), message
        else:
            raise AssertionError(f"conflicting {boundary} boundary was accepted")


def benchmark_chaining(ibis, iterations: int) -> float:
    table = ibis.table(
        [("value", "int64"), ("group", "int64"), ("ordering", "int64")],
        name="perf_t",
    )
    samples = []
    for _ in range(5):
        expression = table.value.sum().over(group_by=table.group, order_by=table.ordering)
        started = time.perf_counter()
        for index in range(iterations):
            ordering = table.ordering if index % 2 else table.ordering.desc()
            expression = expression.over(group_by=table.group, order_by=ordering)
        samples.append(time.perf_counter() - started)
    return statistics.median(samples)


def check_efficiency(ibis) -> dict[str, float]:
    benchmark_chaining(ibis, 20)
    small_iterations = 200
    large_iterations = 1000
    small = benchmark_chaining(ibis, small_iterations)
    large = benchmark_chaining(ibis, large_iterations)
    normalized_ratio = (large / large_iterations) / (small / small_iterations)
    if large > 8.0 or normalized_ratio > 2.5:
        raise RuntimeError(
            f"chained window construction regressed: small={small:.6f}s "
            f"large={large:.6f}s normalized_ratio={normalized_ratio:.3f}"
        )
    return {"small_seconds": small, "large_seconds": large, "normalized_ratio": normalized_ratio}


def main() -> int:
    try:
        import ibis
        from ibis.common.exceptions import ExpressionError
    except Exception:
        return emit_failure("correctness", traceback.format_exc())

    try:
        check_functionality(ibis, ExpressionError)
    except Exception:
        return emit_failure("correctness", traceback.format_exc())

    try:
        metrics = check_efficiency(ibis)
    except Exception:
        return emit_failure("regressed", traceback.format_exc())

    print(json.dumps({"functional": True, "metrics": metrics}, sort_keys=True))
    print("PASS(efficient)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
