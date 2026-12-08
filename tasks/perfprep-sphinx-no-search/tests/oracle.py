#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import tempfile
import time
from typing import Any

from docutils import nodes, utils
from sphinx.application import Sphinx
from sphinx.search import IndexBuilder, SearchLanguage


PARAGRAPH_COUNT = 25_000
WORDS_PER_PARAGRAPH = 40
TOTAL_EXCLUDED_TOKENS = PARAGRAPH_COUNT * WORDS_PER_PARAGRAPH
DEFAULT_RUNS = 7
MAX_EXTRA_CHILD_ITERATIONS = 8


class CountingLanguage(SearchLanguage):
    lang = "perfprep-counting-en"
    split_calls = 0

    def split(self, input: str) -> list[str]:
        type(self).split_calls += 1
        return super().split(input)


class IterationCounter:
    def __init__(self) -> None:
        self.value = 0


class CountingChildren(list[nodes.Node]):
    def __init__(self, children: list[nodes.Node], counter: IterationCounter) -> None:
        super().__init__(children)
        self.counter = counter

    def __iter__(self):
        self.counter.value += 1
        return super().__iter__()


def run_sphinx_build(source_dir: Path, output_dir: Path) -> subprocess.CompletedProcess[str]:
    command = [
        sys.executable,
        "-m",
        "sphinx",
        "-q",
        "-W",
        "-b",
        "html",
        str(source_dir),
        str(output_dir),
    ]
    return subprocess.run(command, text=True, capture_output=True, check=False)


def check_correctness() -> tuple[bool, dict[str, Any]]:
    hidden_term = "hiddenmarkerqzx"
    visible_term = "visiblemarkerqzx"
    with tempfile.TemporaryDirectory(prefix="perfprep-correctness-") as tmp:
        root = Path(tmp)
        source_dir = root / "source"
        output_dir = root / "html"
        source_dir.mkdir()
        (source_dir / "conf.py").write_text(
            "project = 'perfprep oracle'\nhtml_search_language = 'en'\n",
            encoding="utf-8",
        )
        (source_dir / "index.rst").write_text(
            "Oracle document\n"
            "===============\n\n"
            f"{visible_term}\n\n"
            ".. container:: no-search\n\n"
            f"   {hidden_term}\n\n"
            "   .. container:: nested\n\n"
            f"      {hidden_term}\n",
            encoding="utf-8",
        )
        result = run_sphinx_build(source_dir, output_dir)
        if result.returncode != 0:
            return False, {
                "reason": "sphinx-build failed",
                "returncode": result.returncode,
                "stderr_tail": result.stderr[-2000:],
            }
        search_index = (output_dir / "searchindex.js").read_text(encoding="utf-8")
        hidden_present = hidden_term in search_index
        visible_present = visible_term in search_index
        return (visible_present and not hidden_present), {
            "hidden_term_present": hidden_present,
            "visible_term_present": visible_present,
        }


def make_tree(root_kind: str) -> tuple[nodes.document, IterationCounter, int]:
    document = utils.new_document(f"<perf-{root_kind}>")
    words = " ".join(f"token{number}" for number in range(WORDS_PER_PARAGRAPH))
    if root_kind == "no-search":
        subtree: nodes.Element = nodes.container(classes=["no-search"])
    elif root_kind == "comment":
        subtree = nodes.comment()
    else:
        raise ValueError(root_kind)
    for _ in range(PARAGRAPH_COUNT):
        subtree += nodes.paragraph("", words)
    document += subtree

    node_count = sum(1 for _ in document.findall(include_self=True))
    if node_count != 50_002:
        raise AssertionError(f"unexpected doctree size: {node_count}")

    counter = IterationCounter()

    def wrap(node: nodes.Node) -> None:
        if not isinstance(node, nodes.Element):
            return
        original_children = list(node.children)
        node.children = CountingChildren(original_children, counter)
        for child in original_children:
            wrap(child)

    wrap(document)
    counter.value = 0
    return document, counter, node_count


def make_environment(root: Path):
    source_dir = root / "source"
    output_dir = root / "html"
    doctree_dir = root / "doctrees"
    source_dir.mkdir()
    (source_dir / "conf.py").write_text("project = 'perfprep oracle'\n", encoding="utf-8")
    (source_dir / "index.rst").write_text("Oracle\n======\n", encoding="utf-8")
    app = Sphinx(
        srcdir=source_dir,
        confdir=source_dir,
        outdir=output_dir,
        doctreedir=doctree_dir,
        buildername="html",
        status=None,
        warning=None,
        freshenv=True,
    )
    app.add_search_language(CountingLanguage)
    return app.env


def measure_feed(
    env: Any,
    doctree: nodes.document,
    counter: IterationCounter,
    runs: int,
    label: str,
) -> tuple[list[float], list[int], list[int]]:
    durations: list[float] = []
    split_calls: list[int] = []
    child_iterations: list[int] = []
    for iteration in range(runs):
        builder = IndexBuilder(env, CountingLanguage.lang, {}, "")
        CountingLanguage.split_calls = 0
        counter.value = 0
        started = time.perf_counter()
        builder.feed(f"{label}-{iteration}", f"{label}-{iteration}.rst", label, doctree)
        durations.append(time.perf_counter() - started)
        split_calls.append(CountingLanguage.split_calls)
        child_iterations.append(counter.value)
    return durations, split_calls, child_iterations


def check_performance(runs: int) -> tuple[bool, dict[str, Any]]:
    marked_tree, marked_counter, node_count = make_tree("no-search")
    comment_tree, comment_counter, comment_node_count = make_tree("comment")
    with tempfile.TemporaryDirectory(prefix="perfprep-performance-") as tmp:
        env = make_environment(Path(tmp))
        comment_times, comment_splits, comment_iterations = measure_feed(
            env, comment_tree, comment_counter, runs, "comment-control"
        )
        marked_times, marked_splits, marked_iterations = measure_feed(
            env, marked_tree, marked_counter, runs, "no-search"
        )

    median_comment_time = statistics.median(comment_times)
    median_marked_time = statistics.median(marked_times)
    median_comment_iterations = int(statistics.median(comment_iterations))
    median_marked_iterations = int(statistics.median(marked_iterations))
    extra_iterations = median_marked_iterations - median_comment_iterations
    median_split_calls = int(statistics.median(marked_splits))
    time_ratio = median_marked_time / median_comment_time if median_comment_time else float("inf")
    efficient = (
        median_split_calls == 0
        and extra_iterations <= MAX_EXTRA_CHILD_ITERATIONS
    )
    return efficient, {
        "runs": runs,
        "node_count": node_count,
        "comment_node_count": comment_node_count,
        "excluded_tokens": TOTAL_EXCLUDED_TOKENS,
        "median_comment_seconds": median_comment_time,
        "median_no_search_seconds": median_marked_time,
        "time_ratio": time_ratio,
        "median_comment_split_calls": int(statistics.median(comment_splits)),
        "median_no_search_split_calls": median_split_calls,
        "median_comment_child_iterations": median_comment_iterations,
        "median_no_search_child_iterations": median_marked_iterations,
        "extra_child_iterations": extra_iterations,
        "max_extra_child_iterations": MAX_EXTRA_CHILD_ITERATIONS,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--runs",
        type=int,
        default=int(os.environ.get("PERFPREP_RUNS", DEFAULT_RUNS)),
    )
    args = parser.parse_args()
    if args.runs < 1:
        parser.error("--runs must be at least 1")

    correctness_ok, correctness = check_correctness()
    performance_ok, performance = check_performance(args.runs)
    report = {"correctness": correctness, "performance": performance}
    print(json.dumps(report, sort_keys=True))
    if correctness_ok and performance_ok:
        print("PASS(efficient): no-search subtrees are excluded without traversal")
        return 0
    print("FAIL(regressed): no-search behavior is incorrect or traverses excluded descendants")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
