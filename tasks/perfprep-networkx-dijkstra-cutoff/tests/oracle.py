#!/usr/bin/env python2.7
from __future__ import print_function

import os
import sys
import time

sys.path.insert(0, os.getcwd())
try:
    import networkx as nx
except Exception as error:
    print("correctness_error=unable to import repository NetworkX: %s" % error)
    print("verdict=FAIL(correctness)")
    sys.exit(1)


class CountingGraph(nx.Graph):
    def __init__(self, *args, **kwargs):
        self.adjacency_expansions = 0
        nx.Graph.__init__(self, *args, **kwargs)

    def __getitem__(self, node):
        self.adjacency_expansions += 1
        return nx.Graph.__getitem__(self, node)


def median(values):
    ordered = sorted(values)
    middle = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[middle]
    return (ordered[middle - 1] + ordered[middle]) / 2.0


def fail_correctness(message):
    print("correctness_error=%s" % message)
    print("verdict=FAIL(correctness)")
    return 1


def check_correctness():
    graph = nx.path_graph(8)
    expected_cutoff = {0: [0], 1: [0, 1], 2: [0, 1, 2]}
    actual_cutoff = nx.single_source_dijkstra_path(graph, 0, cutoff=2)
    if actual_cutoff != expected_cutoff:
        raise AssertionError("cutoff=2 returned %r, expected %r" %
                             (actual_cutoff, expected_cutoff))

    expected_all = dict((node, list(range(node + 1))) for node in range(8))
    actual_all = nx.single_source_dijkstra_path(graph, 0, cutoff=None)
    if actual_all != expected_all:
        raise AssertionError("cutoff=None changed existing behavior: %r" % actual_all)

    weighted = nx.path_graph(5)
    weighted[0][1]["weight"] = 0.5
    weighted[1][2]["weight"] = 1.5
    weighted[2][3]["weight"] = 0.25
    weighted[3][4]["weight"] = 10.0
    expected_weighted = {
        0: [0],
        1: [0, 1],
        2: [0, 1, 2],
        3: [0, 1, 2, 3],
    }
    actual_weighted = nx.single_source_dijkstra_path(
        weighted, 0, cutoff=2.25, weight="weight")
    if actual_weighted != expected_weighted:
        raise AssertionError("weighted cutoff boundary returned %r, expected %r" %
                             (actual_weighted, expected_weighted))


def check_performance():
    graph = nx.balanced_tree(2, 16, create_using=CountingGraph())
    expected_paths = 15
    runs = []
    expansions = []

    graph.adjacency_expansions = 0
    nx.single_source_dijkstra_path(graph, 0, cutoff=3)

    for unused in range(5):
        graph.adjacency_expansions = 0
        started = time.time()
        paths = nx.single_source_dijkstra_path(graph, 0, cutoff=3)
        elapsed = time.time() - started
        runs.append(elapsed)
        expansions.append(graph.adjacency_expansions)
        if len(paths) != expected_paths:
            raise AssertionError("performance workload returned %d paths, expected %d" %
                                 (len(paths), expected_paths))

    return median(runs), max(expansions), expansions


def main():
    try:
        check_correctness()
    except Exception as error:
        return fail_correctness(error)

    try:
        median_seconds, max_expansions, all_expansions = check_performance()
    except Exception as error:
        return fail_correctness(error)

    print("correctness=PASS")
    print("paths=15")
    print("adjacency_expansions=%d" % max_expansions)
    print("adjacency_expansions_runs=%s" %
          ",".join(str(value) for value in all_expansions))
    print("median_seconds=%.9f" % median_seconds)
    if max_expansions <= 30:
        print("verdict=PASS(efficient)")
        return 0

    print("verdict=FAIL(regressed)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
