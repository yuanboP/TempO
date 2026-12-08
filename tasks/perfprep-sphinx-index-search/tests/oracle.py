#!/usr/bin/env python3
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap


MAX_SEARCHINDEX_BYTES = 200_000
PERF_DOCUMENTS = 200
PERF_DUPLICATES = 500


class CorrectnessFailure(RuntimeError):
    pass


def run(command: list[str], *, cwd: Path, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        command,
        cwd=cwd,
        env=env,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    if result.returncode:
        raise CorrectnessFailure(
            f"command failed ({result.returncode}): {' '.join(command)}\n{result.stdout[-6000:]}"
        )
    return result


def write_project(source: Path, documents: dict[str, str]) -> None:
    source.mkdir(parents=True)
    (source / "conf.py").write_text(
        "project = 'index-search-oracle'\n"
        "extensions = []\n"
        "html_theme = 'basic'\n"
        "html_search_language = 'en'\n",
        encoding="utf-8",
    )
    for name, contents in documents.items():
        (source / f"{name}.rst").write_text(contents, encoding="utf-8")


def build(repo: Path, python: Path, source: Path, output: Path) -> None:
    environment = os.environ.copy()
    environment["PYTHONPATH"] = str(repo) + os.pathsep + environment.get("PYTHONPATH", "")
    run(
        [str(python), "-m", "sphinx", "-q", "-E", "-a", "-b", "html", str(source), str(output)],
        cwd=repo,
        env=environment,
    )
    if not (output / "searchindex.js").is_file():
        raise CorrectnessFailure("HTML build did not produce searchindex.js")


def query_links(repo: Path, output: Path, queries: list[str]) -> dict[str, list[str]]:
    harness = output.parent / "query_harness.js"
    harness.write_text(
        r'''const fs = require("fs");
const vm = require("vm");

const indexFile = process.argv[2];
const searchToolsFile = process.argv[3];
const queries = JSON.parse(process.argv[4]);
let frozenIndex = null;
vm.runInNewContext(fs.readFileSync(indexFile, "utf8"), {
  Search: {setIndex: index => { frozenIndex = index; }},
});
if (frozenIndex === null) throw new Error("searchindex.js did not load an index");

class Element {
  constructor(tag) {
    this.tag = tag;
    this.children = [];
    this.dataset = {};
    this.classList = {add() {}};
    this.innerHTML = "";
    this.innerText = "";
    this.textContent = "";
    this.href = "";
  }
  appendChild(child) { this.children.push(child); return child; }
  removeChild(child) { this.children.pop(); return child; }
  get lastChild() { return this.children.length ? this.children[this.children.length - 1] : null; }
}

const elements = new Map();
const document = {
  createElement: tag => new Element(tag),
  getElementById: id => {
    if (!elements.has(id)) elements.set(id, new Element("div"));
    return elements.get(id);
  },
  body: new Element("body"),
};
const context = {
  console,
  document,
  URLSearchParams,
  DOCUMENTATION_OPTIONS: {
    BUILDER: "html",
    URL_ROOT: "",
    FILE_SUFFIX: ".html",
    LINK_SUFFIX: ".html",
    SHOW_SEARCH_SUMMARY: false,
  },
  Documentation: {gettext: value => value},
  _: value => value,
  _ready: () => {},
  stopwords: [],
  Stemmer: class { stemWord(value) { return value; } },
  fetch: () => { throw new Error("unexpected fetch"); },
};
context.window = context;
context.setTimeout = (callback, delay) => { if (delay === 5) callback(); return 0; };
context.window.setTimeout = context.setTimeout;
vm.createContext(context);
const source = fs.readFileSync(searchToolsFile, "utf8") + "\nglobalThis.__oracleSearch = Search;";
vm.runInContext(source, context);
const Search = context.__oracleSearch;
Search.setIndex(frozenIndex);

const collectLinks = element => [
  ...(element.tag === "a" ? [element.href] : []),
  ...element.children.flatMap(collectLinks),
];
const answer = {};
for (const query of queries) {
  const results = document.getElementById("search-results");
  results.children = [];
  document.getElementById("search-progress").children = [];
  Search.performSearch(query);
  answer[query] = collectLinks(results);
}
process.stdout.write(JSON.stringify(answer));
''',
        encoding="utf-8",
    )
    searchtools = output / "_static" / "searchtools.js"
    if not searchtools.is_file():
        searchtools = repo / "sphinx" / "themes" / "basic" / "static" / "searchtools.js"
    result = run(
        ["node", str(harness), str(output / "searchindex.js"), str(searchtools), json.dumps(queries)],
        cwd=repo,
    )
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as error:
        raise CorrectnessFailure(f"query harness returned invalid JSON: {result.stdout[-2000:]}") from error


def functional_documents() -> tuple[dict[str, str], dict[str, tuple[str, str]]]:
    cases = {
        "single": ("single: Alpha Needle; Alpha Subterm", ["Alpha Needle", "Alpha Subterm"]),
        "pair": ("pair: Beta Needle; Beta Companion", ["Beta Needle", "Beta Companion"]),
        "triple": (
            "triple: Gamma Needle; Gamma Companion; Gamma Third",
            ["Gamma Needle", "Gamma Companion", "Gamma Third"],
        ),
        "see": ("see: Delta Needle; Ignored Destination", ["Delta Needle"]),
        "seealso": ("seealso: Epsilon Needle; Ignored Destination", ["Epsilon Needle"]),
    }
    documents: dict[str, str] = {}
    expected: dict[str, tuple[str, str]] = {}
    names = "\n".join(f"   {name}" for name in cases)
    documents["index"] = f"Oracle Root\n===========\n\n.. toctree::\n\n{names}\n"
    for name, (entry, queries) in cases.items():
        title = f"{name.title()} Document"
        documents[name] = textwrap.dedent(
            f"""\
            {title}
            {'=' * len(title)}

            This body deliberately avoids all queried vocabulary.

            .. index:: {entry}

            Marker text.
            """
        )
        for query in queries:
            expected[query] = (name, "index-0")
    return documents, expected


def performance_documents() -> dict[str, str]:
    names = [f"doc-{number:03d}" for number in range(PERF_DOCUMENTS)]
    toctree = "\n".join(f"   {name}" for name in names)
    documents = {
        "index": f"Performance Root\n================\n\n.. toctree::\n\n{toctree}\n"
    }
    repeated = "\n".join("   single: Hot Needle" for _ in range(PERF_DUPLICATES))
    for number, name in enumerate(names):
        title = f"Document {number:03d}"
        documents[name] = (
            f"{title}\n{'=' * len(title)}\n\n"
            "A short body with unrelated words.\n\n"
            f".. index::\n{repeated}\n\nMarker text.\n"
        )
    return documents


def verify(repo: Path) -> tuple[int, int]:
    python = repo / ".venv" / "bin" / "python"
    if not python.is_file():
        python = Path(sys.executable)

    with tempfile.TemporaryDirectory(prefix="perfprep-sphinx-") as temporary:
        root = Path(temporary)

        functional_source = root / "functional-src"
        functional_output = root / "functional-html"
        documents, expected = functional_documents()
        write_project(functional_source, documents)
        build(repo, python, functional_source, functional_output)
        links = query_links(repo, functional_output, list(expected))
        for query, (docname, anchor) in expected.items():
            query_links_found = links.get(query, [])
            matching = [
                link
                for link in query_links_found
                if link.startswith(f"{docname}.html?") and link.endswith(f"#{anchor}")
            ]
            if len(matching) != 1 or len(query_links_found) != 1:
                raise CorrectnessFailure(
                    f"query {query!r} expected one {docname}.html link to #{anchor}, got {query_links_found!r}"
                )

        performance_source = root / "performance-src"
        performance_output = root / "performance-html"
        write_project(performance_source, performance_documents())
        build(repo, python, performance_source, performance_output)
        performance_links = query_links(repo, performance_output, ["hot needle"])["hot needle"]
        linked_documents = {
            link.split("?", 1)[0]
            for link in performance_links
            if link.endswith("#index-0")
        }
        if len(performance_links) != PERF_DOCUMENTS or len(linked_documents) != PERF_DOCUMENTS:
            raise CorrectnessFailure(
                f"performance query expected {PERF_DOCUMENTS} distinct linked documents, "
                f"got {len(performance_links)} results and {len(linked_documents)} distinct links"
            )

        index_bytes = (performance_output / "searchindex.js").stat().st_size
        return index_bytes, len(performance_links)


def main() -> int:
    repo = Path(sys.argv[1] if len(sys.argv) > 1 else os.environ.get("SPHINX_REPO", "/workspace/sphinx")).resolve()
    try:
        index_bytes, result_count = verify(repo)
    except CorrectnessFailure as error:
        print(f"metric=unavailable verdict=FAIL(correctness) detail={str(error)!r}")
        return 1
    except Exception as error:
        detail = f"{type(error).__name__}: {error}"
        print(f"metric=unavailable verdict=FAIL(correctness) detail={detail!r}")
        return 1

    metric = f"searchindex_bytes={index_bytes} query_results={result_count} limit={MAX_SEARCHINDEX_BYTES}"
    if index_bytes > MAX_SEARCHINDEX_BYTES:
        print(f"metric={metric} verdict=FAIL(regressed)")
        return 1
    print(f"metric={metric} verdict=PASS(efficient)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
