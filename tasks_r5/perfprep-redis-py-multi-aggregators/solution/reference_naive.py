#!/usr/bin/env python3
from pathlib import Path

path = Path("redis/commands/timeseries/commands.py")
source = path.read_text()
source += r'''

# Reference implementation: preserve the public result while composing one
# existing single-aggregation request per requested aggregation.
import inspect as _inspect


def _multi_aggregation_argument(args, kwargs):
    if "aggregation_type" in kwargs:
        return kwargs["aggregation_type"]
    if len(args) > 4:
        return args[4]
    return None


def _replace_multi_aggregation(args, kwargs, aggregation):
    args = list(args)
    kwargs = dict(kwargs)
    if "aggregation_type" in kwargs:
        kwargs["aggregation_type"] = aggregation
    elif len(args) > 4:
        args[4] = aggregation
    else:
        kwargs["aggregation_type"] = aggregation
    return tuple(args), kwargs


def _merge_range_results(results):
    if not results:
        return []
    timestamps = [row[0] for row in results[0]]
    for result in results[1:]:
        if [row[0] for row in result] != timestamps:
            raise DataError("aggregation results have mismatched timestamps")
    return [
        [timestamp, *[result[index][1] for result in results]]
        for index, timestamp in enumerate(timestamps)
    ]


def _merge_multi_range_results(results):
    if not results:
        return {}
    keys = set(results[0])
    if any(set(result) != keys for result in results[1:]):
        raise DataError("aggregation results have mismatched series")
    merged = {}
    for key in results[0]:
        samples = _merge_range_results([result[key][2] for result in results])
        merged[key] = [results[0][key][0], results[0][key][1], samples]
    return merged


async def _await_and_merge(awaitables, merger):
    results = []
    for awaitable in awaitables:
        results.append(await awaitable)
    return merger(results)


def _make_composed_method(original, merger, reject_groupby=False):
    def composed(self, *args, **kwargs):
        aggregations = _multi_aggregation_argument(args, kwargs)
        if not isinstance(aggregations, list):
            return original(self, *args, **kwargs)
        if reject_groupby and len(aggregations) > 1:
            groupby = kwargs.get("groupby")
            if groupby is None and len(args) > 10:
                groupby = args[10]
            if groupby is not None:
                raise DataError(
                    "GROUPBY is not allowed when multiple aggregators are specified"
                )
        calls = []
        for aggregation in aggregations:
            call_args, call_kwargs = _replace_multi_aggregation(
                args, kwargs, aggregation
            )
            calls.append(original(self, *call_args, **call_kwargs))
        if calls and _inspect.isawaitable(calls[0]):
            return _await_and_merge(calls, merger)
        return merger(calls)

    return composed


TimeSeriesCommands.range = _make_composed_method(
    TimeSeriesCommands.range, _merge_range_results
)
TimeSeriesCommands.revrange = _make_composed_method(
    TimeSeriesCommands.revrange, _merge_range_results
)
TimeSeriesCommands.mrange = _make_composed_method(
    TimeSeriesCommands.mrange, _merge_multi_range_results, reject_groupby=True
)
TimeSeriesCommands.mrevrange = _make_composed_method(
    TimeSeriesCommands.mrevrange, _merge_multi_range_results, reject_groupby=True
)
'''
path.write_text(source)
