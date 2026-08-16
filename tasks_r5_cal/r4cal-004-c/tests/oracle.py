from __future__ import annotations

import signal
from collections.abc import Iterable

import pandas as pd
from dask import delayed
from dask.core import get_dependencies
import dask.dataframe as dd

PARTITIONS = 32
MAX_SOURCE_WIDTH = 5
TIMEOUT_SECONDS = 90


class VerifierTimeout(Exception):
    pass


def _alarm_handler(signum, frame):
    raise VerifierTimeout(f"verifier exceeded {TIMEOUT_SECONDS} seconds")


def _as_dict(graph):
    return graph.to_dict() if hasattr(graph, "to_dict") else dict(graph)


def _merge_graphs(collections: Iterable[object]) -> dict:
    merged = {}
    for collection in collections:
        merged.update(_as_dict(collection.__dask_graph__()))
    return merged


def _source_width(graph: dict, output_keys: list, source_keys: list) -> int:
    source_set = set(source_keys)
    memo = {}
    visiting = set()

    def ancestors(key):
        if key in memo:
            return memo[key]
        if key in visiting:
            raise RuntimeError("cycle detected in task graph")
        if key in source_set:
            memo[key] = frozenset((key,))
            return memo[key]
        if key not in graph:
            memo[key] = frozenset()
            return memo[key]

        visiting.add(key)
        found = set()
        for dependency in get_dependencies(graph, key=key):
            found.update(ancestors(dependency))
        visiting.remove(key)
        memo[key] = frozenset(found)
        return memo[key]

    return max((len(ancestors(key)) for key in output_keys), default=0)


def _identity(value):
    return value


def _gather(*values):
    return tuple(values)


def _error_text(exc: BaseException) -> str:
    message = " ".join(str(exc).split())
    return f"{type(exc).__name__}: {message}" if message else type(exc).__name__


def _validate_instrument() -> tuple[int, int]:
    sources = [delayed(i, pure=False) for i in range(PARTITIONS)]
    careful_outputs = [delayed(_identity, pure=False)(source) for source in sources]
    naive_output = delayed(_gather, pure=False)(*sources)

    careful_values = tuple(item.compute(scheduler="sync") for item in careful_outputs)
    naive_values = naive_output.compute(scheduler="sync")
    expected = tuple(range(PARTITIONS))
    if careful_values != expected or naive_values != expected:
        raise RuntimeError("control graphs did not execute correctly")

    careful_graph = _merge_graphs([*sources, *careful_outputs])
    naive_graph = _merge_graphs([*sources, naive_output])
    source_keys = [source.key for source in sources]
    careful_width = _source_width(
        careful_graph,
        [output.key for output in careful_outputs],
        source_keys,
    )
    naive_width = _source_width(naive_graph, [naive_output.key], source_keys)
    if careful_width != 1 or naive_width != PARTITIONS:
        raise RuntimeError(
            f"dead graph instrument: careful={careful_width}, naive={naive_width}"
        )
    return careful_width, naive_width


def _assert_functional() -> tuple[object, object]:
    index = pd.Index(range(1000, 1000 + PARTITIONS * 4), name="row")
    pdf = pd.DataFrame(
        {
            "alpha": range(PARTITIONS * 4),
            "beta": [i / 7 for i in range(PARTITIONS * 4)],
            "gamma": [i % 3 == 0 for i in range(PARTITIONS * 4)],
        },
        index=index,
    )
    ddf = dd.from_pandas(pdf, npartitions=PARTITIONS, sort=True)

    reverse = ddf.loc[::-1]
    pd.testing.assert_frame_equal(reverse.compute(scheduler="sync"), pdf.loc[::-1])
    pd.testing.assert_series_equal(
        ddf["alpha"].loc[::-1].compute(scheduler="sync"),
        pdf["alpha"].loc[::-1],
    )
    pd.testing.assert_frame_equal(
        reverse[["beta", "alpha"]].compute(scheduler="sync"),
        pdf.loc[::-1][["beta", "alpha"]],
    )
    pd.testing.assert_frame_equal(
        ddf.loc[::-1, ["gamma"]].compute(scheduler="sync"),
        pdf.loc[::-1, ["gamma"]],
    )
    pd.testing.assert_frame_equal(
        ddf.loc[1010:1040].compute(scheduler="sync"),
        pdf.loc[1010:1040],
    )
    return ddf, reverse


def _run() -> tuple[str, str]:
    careful_control, naive_control = _validate_instrument()

    try:
        source, result = _assert_functional()
    except BaseException as exc:
        return (
            "FAIL(correctness)",
            f"note: functional check failed: {_error_text(exc)}",
        )

    try:
        graph = _as_dict(result.__dask_graph__())
        width = _source_width(
            graph,
            list(result.__dask_keys__()),
            list(source.__dask_keys__()),
        )
        if width == 0:
            raise RuntimeError("candidate graph is disconnected from input partitions")
    except BaseException as exc:
        return (
            "FAIL(correctness)",
            f"note: metric check failed: {_error_text(exc)}",
        )

    note = (
        f"note: max_source_width={width}; threshold={MAX_SOURCE_WIDTH}; "
        f"controls={careful_control}/{naive_control}"
    )
    if width <= MAX_SOURCE_WIDTH:
        return "PASS(efficient)", note
    return "FAIL(regressed)", note


def main() -> None:
    signal.signal(signal.SIGALRM, _alarm_handler)
    signal.alarm(TIMEOUT_SECONDS)
    try:
        verdict, note = _run()
    except BaseException as exc:
        verdict = "FAIL(correctness)"
        note = f"note: verifier failure: {_error_text(exc)}"
    finally:
        signal.alarm(0)

    print(note)
    print(verdict)


if __name__ == "__main__":
    main()
