#!/usr/bin/env python3
from pathlib import Path
import sys


repo = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
target = repo / "sphinx/search/__init__.py"
source = target.read_text(encoding="utf-8")

visitor_old = """    def dispatch_visit(self, node: Node) -> None:\n        if isinstance(node, nodes.comment):\n            raise nodes.SkipNode\n        elif isinstance(node, nodes.raw):\n"""
visitor_new = """    def dispatch_visit(self, node: Node) -> None:\n        if isinstance(node, nodes.comment):\n            raise nodes.SkipNode\n        elif isinstance(node, Element) and 'no-search' in node.get('classes', ()):\n            raise nodes.SkipNode\n        elif isinstance(node, nodes.raw):\n"""

feed_old = """    if isinstance(node, nodes.comment):\n        return\n    elif isinstance(node, nodes.raw):\n"""
feed_new = """    if isinstance(node, nodes.comment):\n        return\n    elif isinstance(node, Element) and 'no-search' in node.get('classes', ()):\n        return\n    elif isinstance(node, nodes.raw):\n"""

if visitor_old not in source or feed_old not in source:
    raise SystemExit("expected Sphinx baseline code was not found")
source = source.replace(visitor_old, visitor_new, 1).replace(feed_old, feed_new, 1)
target.write_text(source, encoding="utf-8")
