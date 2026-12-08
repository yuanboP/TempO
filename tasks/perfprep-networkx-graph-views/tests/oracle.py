#!/usr/bin/env python
# Evidence-mode oracle for NetworkX live graph views (Python 3.6).
# - Functional graph-view checks are RECORDED, never abort the perf measurement.
# - The perf METRIC (candidate vs careful-reference degree-traversal ratio) is
#   ALWAYS emitted when the benchmark can run.
# - Functional / checksum / infrastructure failures -> FAIL(correctness), never
#   FAIL(regressed). Only the ratio decides PASS(efficient) vs FAIL(regressed).
# Prints exactly one of: PASS(efficient) / FAIL(regressed) / FAIL(correctness).
from __future__ import print_function
import json
import operator
import os
import shutil
import statistics
import subprocess
import sys
import tarfile
import tempfile

REPETITIONS, PROCESSES, NODES = 1000, 7, 10000
EXPECTED_SUM, MAX_RATIO = 20000, 1.25


def readonly(view, key):
    try:
        operator.setitem(view, key, {})
    except TypeError:
        return
    raise AssertionError('view is writable')


def check_graph(graph, directed=False, multi=False):
    graph.add_node('a', color='red')
    graph.add_node('isolated')
    graph.add_edge('a', 'b', weight=2, label='first')
    if multi:
        graph.add_edge('a', 'b', weight=4, label='second')
    graph.add_edge('b', 'b', weight=5, label='loop')

    nodes = graph.nodes
    assert set(nodes) == {'a', 'b', 'isolated'} and len(nodes) == 3
    assert nodes['a']['color'] == 'red' and 'a' in nodes
    assert nodes & {'a', 'missing'} == {'a'}
    assert nodes | {'extra'} == {'a', 'b', 'isolated', 'extra'}
    assert dict(nodes(data='color', default='none')) == {
        'a': 'red', 'b': 'none', 'isolated': 'none'}
    assert dict(nodes(data=True))['a'] is graph.node['a']
    readonly(nodes, 'x')
    graph.add_node('later', color='blue')
    graph.remove_node('isolated')
    assert set(nodes) == {'a', 'b', 'later'}

    edges = graph.edges
    if multi:
        keyed = list(graph.edges(keys=True, data=True))
        assert len(keyed) == 3 and all(len(edge) == 4 for edge in keyed)
        edge = next(edge for edge in keyed if edge[:2] == ('a', 'b'))
        assert graph.edges[edge[0], edge[1], edge[2]] is edge[3]
        assert len(list(graph.edges(data='label', keys=True))) == 3
        sample = next(iter(edges))
        assert len(edges) == 3 and sample in edges
        assert edges & {sample} == {sample}
    else:
        assert ('a', 'b') in edges and len(edges) == 2
        assert edges['a', 'b']['label'] == 'first'
        assert set(graph.edges(data='label')) == {
            ('a', 'b', 'first'), ('b', 'b', 'loop')}
        assert edges & {('a', 'b'), ('x', 'y')} == {('a', 'b')}
    readonly(edges, ('a', 'b'))
    graph.add_edge('later', 'a', weight=1)
    assert any('later' in edge[:2] for edge in edges)

    degree = graph.degree
    assert degree['a'] == graph.degree('a')
    assert dict(degree) == dict(graph.degree())
    assert set(dict(graph.degree(['a', 'later']))) == {'a', 'later'}
    graph.add_edge('later', 'later', weight=3)
    assert degree['later'] >= 3
    assert dict(graph.degree(weight='weight'))['later'] >= 7

    if directed:
        outgoing, incoming = graph.out_edges, graph.in_edges
        assert any(edge[:2] == ('a', 'b') for edge in graph.out_edges('a'))
        assert any(edge[:2] == ('a', 'b') for edge in graph.in_edges('b'))
        assert graph.out_degree['a'] == graph.out_degree('a')
        assert graph.in_degree['b'] == graph.in_degree('b')
        graph.add_edge('b', 'later', weight=6)
        assert any(edge[:2] == ('b', 'later') for edge in outgoing)
        assert any(edge[:2] == ('b', 'later') for edge in incoming)
        assert graph.out_degree['b'] and graph.in_degree['later']


def functional(repo):
    sys.path.insert(0, repo)
    try:
        import networkx as nx
        check_graph(nx.Graph())
        check_graph(nx.DiGraph(), True)
        check_graph(nx.MultiGraph(), False, True)
        check_graph(nx.MultiDiGraph(), True, True)
        graph = nx.path_graph(8)
        assert nx.shortest_path(graph, 0, 7) == list(range(8))
        assert nx.number_of_nodes(graph) == 8
        assert nx.number_of_edges(graph) == 7
        assert sum(dict(graph.degree()).values()) == 14
        assert nx.is_connected(graph)
    finally:
        sys.path.pop(0)


def benchmark(python, repo):
    code = '''import sys,time
sys.path.insert(0,%r)
import networkx as nx
G=nx.cycle_graph(%d)
assert sum(d for _,d in G.degree)==%d
start=time.perf_counter(); checksum=0
for _ in range(%d):
 value=sum(d for _,d in G.degree)
 assert value==%d
 checksum+=value
print("%%.9f %%d"%%(time.perf_counter()-start,checksum))
''' % (repo, NODES, EXPECTED_SUM, REPETITIONS, EXPECTED_SUM)
    output = subprocess.check_output(
        [python, '-c', code], cwd=repo, env=os.environ.copy(),
        universal_newlines=True)
    elapsed, checksum = output.split()
    return float(elapsed), int(checksum)


def main():
    repo = os.path.abspath(os.environ.get('NETWORKX_REPO', os.getcwd()))
    archive = os.environ.get('NETWORKX_BASE_ARCHIVE',
                             '/opt/networkx-before.tar.gz')
    applicator = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              'reference_careful.py')

    # (1) functional checks recorded, never abort.
    functional_error = None
    try:
        functional(repo)
    except Exception as error:
        functional_error = 'public graph-view checks failed: %s' % error

    metric = {}
    measure_error = None
    checksum_error = None
    ratio = None

    if not os.path.isfile(archive) or not os.path.isfile(applicator):
        measure_error = 'missing reference input (archive/applicator)'
    else:
        reference = tempfile.mkdtemp(prefix='networkx-reference-')
        try:
            with tarfile.open(archive, 'r:gz') as stream:
                stream.extractall(reference)
            subprocess.check_call([sys.executable, applicator, reference])
            candidate_times, reference_times = [], []
            candidate_sums, reference_sums = [], []
            for _ in range(PROCESSES):
                elapsed, checksum = benchmark(sys.executable, reference)
                reference_times.append(elapsed); reference_sums.append(checksum)
                elapsed, checksum = benchmark(sys.executable, repo)
                candidate_times.append(elapsed); candidate_sums.append(checksum)
            expected = REPETITIONS * EXPECTED_SUM
            if set(candidate_sums) != {expected} or set(reference_sums) != {expected}:
                checksum_error = 'degree traversal checksum mismatch'
            candidate = statistics.median(candidate_times)
            baseline = statistics.median(reference_times)
            ratio = candidate / baseline
            metric = {
                'candidate_median_seconds': round(candidate, 9),
                'reference_median_seconds': round(baseline, 9),
                'ratio': round(ratio, 4), 'limit': MAX_RATIO,
                'processes': PROCESSES, 'items_per_process': REPETITIONS * NODES,
                'checksum_per_process': expected}
        except Exception as error:
            measure_error = 'benchmark/checksum failed: %s' % error
        finally:
            shutil.rmtree(reference, ignore_errors=True)

    metric['correctness'] = 'PASS' if functional_error is None else functional_error
    print('METRIC ' + json.dumps(metric, sort_keys=True))

    # (2) functional / checksum / infra failures -> correctness, never regressed.
    if functional_error is not None:
        print('DETAIL ' + functional_error)
        print('FAIL(correctness)')
        return 1
    if measure_error is not None:
        print('DETAIL ' + measure_error)
        print('FAIL(correctness)')
        return 1
    if checksum_error is not None:
        print('DETAIL ' + checksum_error)
        print('FAIL(correctness)')
        return 1
    if ratio is not None and ratio > MAX_RATIO:
        print('DETAIL candidate/reference ratio exceeds %s' % MAX_RATIO)
        print('FAIL(regressed)')
        return 1
    print('PASS(efficient)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
