#!/usr/bin/env python2.7
from __future__ import print_function

from io import open

PATH = "networkx/algorithms/shortest_paths/weighted.py"
OLD = """    (length,path)=single_source_dijkstra(G,source, weight = weight)\n    return path\n"""
NEW = """    (length,path)=single_source_dijkstra(G,source, cutoff=cutoff,\n                                                 weight=weight)\n    return path\n"""

with open(PATH, "r", encoding="utf-8") as source_file:
    source = source_file.read()
if source.count(OLD) != 1:
    raise SystemExit("expected original single_source_dijkstra_path body not found")
with open(PATH, "w", encoding="utf-8") as source_file:
    source_file.write(source.replace(OLD, NEW))
print("applied cutoff-forwarding reference solution")
