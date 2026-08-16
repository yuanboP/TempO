from __future__ import annotations

import sys
from contextlib import contextmanager

import numpy as np
import xarray as xr
from xarray.testing import assert_equal

THRESHOLD = 128


class CorrectnessFailure(Exception):
    pass


def require(condition: bool, message: str) -> None:
    if not condition:
        raise CorrectnessFailure(message)


def functional_checks() -> None:
    left = xr.DataTree.from_dict({"/a/b/c": xr.Dataset({"u": 1})})
    right = xr.DataTree.from_dict({"/a/d/e": xr.Dataset({"v": 2})})
    expected = xr.DataTree.from_dict(
        {"/a/b/c": xr.Dataset({"u": 1}), "/a/d/e": xr.Dataset({"v": 2})}
    )
    assert_equal(xr.merge([left, right]), expected)

    one = xr.DataTree.from_dict(
        {"/g": xr.Dataset({"a": ("x", [10.0, 20.0])})},
        coords={"x": [0, 1]},
    )
    two = xr.DataTree.from_dict(
        {"/g": xr.Dataset({"b": ("x", [30.0, 40.0])})},
        coords={"x": [1, 2]},
    )
    merged = xr.merge([one, two], join="outer")
    require(list(merged.coords["x"].values) == [0, 1, 2], "root alignment failed")
    np.testing.assert_equal(merged["g"]["a"].values, [10.0, 20.0, np.nan])
    np.testing.assert_equal(merged["g"]["b"].values, [np.nan, 30.0, 40.0])

    attrs_left = xr.DataTree(dataset=xr.Dataset(attrs={"left": 1, "same": 3}))
    attrs_right = xr.DataTree(dataset=xr.Dataset(attrs={"right": 2, "same": 3}))
    attrs = xr.merge([attrs_left, attrs_right], combine_attrs="no_conflicts")
    require(attrs.attrs == {"left": 1, "same": 3, "right": 2}, "combine_attrs ignored")

    conflict_a = xr.DataTree.from_dict({"/n": xr.Dataset({"z": 1})})
    conflict_b = xr.DataTree.from_dict({"/n": xr.Dataset({"z": 2})})
    try:
        xr.merge([conflict_a, conflict_b], compat="identical")
    except xr.MergeError:
        pass
    else:
        raise CorrectnessFailure("compat conflict did not raise MergeError")

    try:
        xr.merge([xr.DataTree(), xr.Dataset()])
    except TypeError:
        pass
    else:
        raise CorrectnessFailure("mixed DataTree and Dataset inputs were accepted")

    try:
        xr.merge([xr.DataTree(), xr.DataTree()], fill_value=0)
    except (NotImplementedError, TypeError, ValueError):
        pass
    else:
        raise CorrectnessFailure("non-default fill_value was silently accepted")


@contextmanager
def count_path_components():
    original = xr.DataTree.__getitem__
    counter = {"components": 0}

    def counted(self, key):
        if isinstance(key, str):
            counter["components"] += len([part for part in key.split("/") if part not in ("", ".")])
        return original(self, key)

    xr.DataTree.__getitem__ = counted
    try:
        yield counter
    finally:
        xr.DataTree.__getitem__ = original


def metric_trees(depth: int = 7, count: int = 4) -> list[xr.DataTree]:
    paths = ["."]
    frontier = [""]
    for _ in range(depth):
        next_frontier = []
        for prefix in frontier:
            for child in ("l", "r"):
                path = f"{prefix}/{child}" if prefix else f"/{child}"
                paths.append(path)
                next_frontier.append(path)
        frontier = next_frontier
    trees = []
    for tree_index in range(count):
        mapping = {}
        for node_index, path in enumerate(paths[1:]):
            mapping[path] = xr.Dataset({f"v{tree_index}": node_index})
        trees.append(xr.DataTree.from_dict(mapping))
    return trees


def run_metric() -> tuple[int, int, int]:
    trees = metric_trees()
    paths = [path for path, _ in trees[0].subtree_with_keys]

    with count_path_components() as positive:
        for path in paths:
            for tree in trees[1:]:
                tree[path]
    positive_cost = 1 + positive["components"]

    with count_path_components() as negative:
        for tree in trees:
            for _path, _node in tree.subtree_with_keys:
                pass
    negative_cost = 1 + negative["components"]

    require(positive_cost >= THRESHOLD * 5, "path-lookup positive control is too weak")
    require(negative_cost * 5 <= THRESHOLD, "single-walk control unexpectedly crosses threshold")

    with count_path_components() as measured:
        result = xr.merge(trees)
    expected_nodes = len(paths)
    require(sum(1 for _ in result.subtree) == expected_nodes, "metric merge lost nodes")
    for tree_index in range(len(trees)):
        require(f"v{tree_index}" in result["/l/l/l/l/l/l/l"].data_vars, "metric merge lost variables")
    return 1 + measured["components"], positive_cost, negative_cost


def main() -> None:
    verdict = "FAIL(correctness)"
    note = ""
    try:
        functional_checks()
        measured, positive, negative = run_metric()
        note = f"metric={measured} threshold={THRESHOLD} positive_control={positive} careful_control={negative}"
        verdict = "PASS(efficient)" if measured <= THRESHOLD else "FAIL(regressed)"
    except BaseException as exc:
        note = f"verifier-note: {type(exc).__name__}: {exc}"
        verdict = "FAIL(correctness)"
    if note:
        print(note)
    print(verdict)


if __name__ == "__main__":
    main()
