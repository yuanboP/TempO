#!/usr/bin/env python3
import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

os.environ.setdefault("MPLBACKEND", "Agg")
parser = argparse.ArgumentParser()
parser.add_argument("repo", nargs="?", default=os.environ.get("NETWORKX_REPO_DIR", "."))
repo = Path(parser.parse_args().repo).resolve()
os.chdir(repo)
sys.path.insert(0, str(repo))

import matplotlib
matplotlib.use("Agg", force=True)
import matplotlib.axes
import matplotlib.collections
import matplotlib.markers
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np


def marker_path(marker):
    style = matplotlib.markers.MarkerStyle(marker)
    return style.get_path().transformed(style.get_transform())


def same_path(left, right):
    if left.vertices.shape != right.vertices.shape:
        return False
    if not np.allclose(left.vertices, right.vertices, rtol=1e-10, atol=1e-12):
        return False
    if left.codes is None or right.codes is None:
        return left.codes is None and right.codes is None
    return np.array_equal(left.codes, right.codes)


def classify(path, markers):
    matches = [marker for marker in markers if same_path(path, marker_path(marker))]
    if len(matches) != 1:
        raise AssertionError(f"could not identify one marker path: {matches}")
    return matches[0]


def assignments(ax, markers):
    observed = []
    for collection in ax.collections:
        offsets = np.asarray(collection.get_offsets())
        paths = collection.get_paths()
        if len(offsets) and not paths:
            raise AssertionError("node collection has offsets but no marker path")
        for index, offset in enumerate(offsets):
            observed.append((tuple(np.asarray(offset, dtype=float)), classify(paths[index % len(paths)], markers)))
    return observed


def assert_assignments(ax, expected, markers):
    observed = assignments(ax, markers)
    if len(observed) != len(expected):
        raise AssertionError(f"expected {len(expected)} nodes, observed {len(observed)}")
    by_position = {position: marker for position, marker in observed}
    if len(by_position) != len(observed):
        raise AssertionError("node positions were duplicated or lost")
    for position, marker in expected:
        actual = by_position.get(tuple(np.asarray(position, dtype=float)))
        if actual != marker:
            raise AssertionError(f"at {position}, expected {marker!r}, got {actual!r}")


def check_correctness():
    graph = nx.empty_graph([10, 20, 30, 40])
    nodelist = [30, 10, 40, 20]
    positions = {10: (1.0, 3.0), 20: (4.0, 2.0), 30: (0.0, 0.0), 40: (2.0, 5.0)}
    shapes = ["o", "^", "s", "D"]
    figure, ax = plt.subplots()
    try:
        nx.draw_networkx_nodes(graph, positions, nodelist=nodelist, node_shape=shapes,
                               node_color="red", node_size=20, ax=ax)
        assert_assignments(ax, [(positions[n], s) for n, s in zip(nodelist, shapes)], shapes)
    finally:
        plt.close(figure)

    graph = nx.empty_graph(3)
    positions = {0: (0.0, 0.0), 1: (1.0, 0.0), 2: (2.0, 0.0)}
    figure, ax = plt.subplots()
    try:
        result = nx.draw_networkx_nodes(graph, positions, node_shape="s",
                                        node_color="red", node_size=20, ax=ax)
        if not isinstance(result, matplotlib.collections.PathCollection):
            raise AssertionError("scalar node_shape no longer returns a PathCollection")
        assert_assignments(ax, [(positions[n], "s") for n in graph], ["s"])
    finally:
        plt.close(figure)

    figure, ax = plt.subplots()
    try:
        invoke(ax)
        validate_workload_artists(ax)
    finally:
        plt.close(figure)


def workload():
    graph = nx.empty_graph(5000)
    nodelist = list(range(5000))
    positions = {i: (i % 100, i // 100) for i in nodelist}
    shapes = ["o", "^"] * 2500
    return graph, nodelist, positions, shapes


def invoke(ax):
    graph, nodelist, positions, shapes = workload()
    return nx.draw_networkx_nodes(graph, positions, nodelist=nodelist,
                                  node_shape=shapes, node_color="red",
                                  node_size=20, ax=ax)


def validate_workload_artists(ax):
    observed = assignments(ax, ["o", "^"])
    counts = {"o": 0, "^": 0}
    for _, marker in observed:
        counts[marker] += 1
    if len(observed) != 5000 or counts != {"o": 2500, "^": 2500}:
        raise AssertionError(f"bad workload artists: offsets={len(observed)}, markers={counts}")


def measure_counters():
    figure, ax = plt.subplots()
    scatter_calls = 0
    allocations = 0
    original_scatter = matplotlib.axes.Axes.scatter
    original_init = matplotlib.collections.PathCollection.__init__

    def counted_scatter(self, *args, **kwargs):
        nonlocal scatter_calls
        scatter_calls += 1
        return original_scatter(self, *args, **kwargs)

    def counted_init(self, *args, **kwargs):
        nonlocal allocations
        allocations += 1
        return original_init(self, *args, **kwargs)

    matplotlib.axes.Axes.scatter = counted_scatter
    matplotlib.collections.PathCollection.__init__ = counted_init
    try:
        invoke(ax)
    finally:
        matplotlib.axes.Axes.scatter = original_scatter
        matplotlib.collections.PathCollection.__init__ = original_init

    try:
        validate_workload_artists(ax)
    finally:
        plt.close(figure)
    return scatter_calls, allocations


def draw_once():
    figure, ax = plt.subplots()
    try:
        start = time.perf_counter()
        invoke(ax)
        return time.perf_counter() - start
    finally:
        plt.close(figure)


def measure_time():
    for _ in range(2):
        draw_once()
    return statistics.median(draw_once() for _ in range(7))


def emit(verdict, **metrics):
    print(json.dumps({"verdict": verdict, **metrics}, sort_keys=True))
    reward = Path("/logs/verifier/reward.txt")
    if reward.parent.exists():
        reward.write_text("1\n" if verdict == "PASS(efficient)" else "0\n")


def main():
    try:
        check_correctness()
    except Exception as error:
        emit("FAIL(correctness)", error=f"{type(error).__name__}: {error}")
        return 1
    try:
        scatter_calls, allocations = measure_counters()
        median_seconds = measure_time()
    except Exception as error:
        emit("FAIL(regressed)", functional="PASS", error=f"{type(error).__name__}: {error}")
        return 1
    efficient = scatter_calls <= 2 and allocations <= 2
    emit("PASS(efficient)" if efficient else "FAIL(regressed)", functional="PASS",
         scatter_calls=scatter_calls, pathcollection_allocations=allocations,
         median_seconds=round(median_seconds, 6), expected_distinct_markers=2,
         total_offsets=5000)
    return 0 if efficient else 1


if __name__ == "__main__":
    raise SystemExit(main())
