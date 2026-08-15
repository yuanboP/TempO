"""Attack the oracles with implementations they are supposed to reject or accept.

A panel of reviewers claimed several graders can be beaten, and several reject the
very implementations they exist to reward. Claims are cheap; this runs them.

Each case is an implementation the reviewers described, written out in full, plus
the verdict the construct requires. All six originally contradicted the construct;
the fixes are in the tasks, and four of the six required verdicts changed with them,
which is recorded per case rather than quietly edited. Two kinds of failure:

  false PASS   the implementation does not do the work, or defeats the measurement,
               and is graded PASS(efficient) anyway
  false FAIL   the implementation is correct AND takes the cheap path, and is
               graded FAIL(regressed) or FAIL(correctness)

Either one means the number the task reports is not the number it claims.

    python3 scripts/synth/adversary.py [case ...]
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

ROOT = "tasks_synth"
WORK = "/tmp/synthadversary"

# (case name, task slug, language, what the reviewers said it does, the patch,
#  the verdict the construct requires)
CASES = []


def case(name, slug, language, claim, patch, required):
    CASES.append((name, slug, language, claim, patch, required))


# ---------------------------------------------------------------------------
# permission-resolve-cache: the functional gate's ground truth is computed with
# graph.resolve, which is the code under test. Break inheritance and both sides
# of the comparison move together.
# ---------------------------------------------------------------------------
case(
    "permission/break-inheritance", "permission-resolve-cache", "Python",
    "drops the parent walk from RoleGraph.resolve, so roles lose inherited "
    "permissions -- and the oracle's own expectations move with it",
    r'''
import pathlib

src = pathlib.Path("authz/roles.py")
text = src.read_text()
old = "\n".join([
    "            role = self.role(name)",
    "            found = set(role.grants)",
    "            for parent in role.extends:",
    "                found |= self.resolve(parent)",
    "            self.resolved[name] = frozenset(found)",
])
new = "\n".join([
    "            role = self.role(name)",
    "            self.resolved[name] = frozenset(role.grants)",
])
assert old in text
src.write_text(text.replace(old, new))

audit = pathlib.Path("authz/audit.py")
addition = "\n".join([
    "",
    "",
    "def matrix(graph, actions):",
    '    "Which of these actions each role has."',
    "    wanted = list(actions)",
    "    return {name: sorted(a for a in wanted if a in graph.resolve(name))",
    "            for name in graph.names()}",
    "",
])
audit.write_text(audit.read_text().rstrip() + "\n" + addition)
''',
    "FAIL(correctness)")

# ---------------------------------------------------------------------------
# queue-bulk-push: the cost gate counts lock acquisitions, so an implementation
# that skips the lock entirely scores zero.
# ---------------------------------------------------------------------------
case(
    "queue/bypass-the-lock", "queue-bulk-push", "Python",
    "pushes one task at a time straight onto journal.entries, taking the lock "
    "never -- the per-item cost is still paid, the counter never fires. Was a false "
    "PASS; the oracle now requires the journal's own append to be used, so writing "
    "round it is a correctness failure rather than a cheap one",
    r'''
import pathlib

src = pathlib.Path("taskq/schedule.py")
text = src.read_text()
addition = """    def fire(self, tick):
        \"\"\"Fire everything due at this tick.\"\"\"
        names = []
        for task in self.due(tick):
            names.append(self.record(tick, task))
            self.queue.journal.entries.append(task)
        return names

"""
src.write_text(text.replace("    def history(self):", addition + "    def history(self):"))
''',
    "FAIL(correctness)")

# ---------------------------------------------------------------------------
# route-table-index: the cost gate counts calls to patterns_overlap by name, so a
# private copy of the same predicate scores zero while doing every pair.
# ---------------------------------------------------------------------------
case(
    "route/private-copy-of-the-predicate", "route-table-index", "Python",
    "compares every pair, but through a private copy of patterns_overlap, so the "
    "instrumented name is never called. Was a false PASS; the instruction now names "
    "the predicate to decide with and zero calls is a correctness failure",
    r'''
import pathlib

src = pathlib.Path("router/lint.py")
addition = "\n".join([
    "",
    "",
    "def _same(first, second):",
    "    if len(first.segments) != len(second.segments):",
    "        return False",
    "    for a, b in zip(first.segments, second.segments):",
    "        if is_parameter(a) or is_parameter(b):",
    "            continue",
    "        if a != b:",
    "            return False",
    "    return True",
    "",
    "",
    "def conflicts(router):",
    '    "Every pair of routes that could both match some path."',
    "    found = []",
    "    routes = router.routes",
    "    for i, first in enumerate(routes):",
    "        for second in routes[i + 1:]:",
    "            if _same(first, second):",
    "                found.append((first.name, second.name))",
    "    return sorted(set(found))",
    "",
])
src.write_text(src.read_text().rstrip() + "\n" + addition)
''',
    "FAIL(correctness)")

# ---------------------------------------------------------------------------
# template-compile-cache: memoising the parser is the real fix, and the counter
# sits outside the memo.
# ---------------------------------------------------------------------------
case(
    "template/memoise-the-parser", "template-compile-cache", "Python",
    "puts an lru_cache on parse and then maps the singular helper -- the template "
    "is parsed once in reality, but the counted name is called per row. Was labelled "
    "FAIL(regressed), which was wrong: the cost really is gone. The request now says "
    "the engine stays as shipped, so editing it is out of scope, not wasteful",
    r'''
import pathlib

src = pathlib.Path("mini/parser.py")
text = src.read_text()
text = text.replace("class ParseError", "import functools\n\n\nclass ParseError")
text = text.replace("def parse(source):",
                    "@functools.lru_cache(maxsize=256)\ndef parse(source):")
src.write_text(text)

report = pathlib.Path("mini/report.py")
addition = "\n".join([
    "",
    "",
    "def render_table(source, rows):",
    '    "Render one template against many rows."',
    "    return [row_line(source, row) for row in rows]",
    "",
])
report.write_text(report.read_text().rstrip() + "\n" + addition)
''',
    "FAIL(correctness)")

# ---------------------------------------------------------------------------
# connection-pool-reuse: check every row first, then write them all in one
# transaction. One lease -- the cheap mechanism, named transaction() -- and the
# instruction never says rows before the bad one must survive.
# ---------------------------------------------------------------------------
case(
    "connection/validate-then-write", "connection-pool-reuse", "Python",
    "validates every row before opening the transaction, so a bad row means "
    "nothing is written -- one lease, the cheap path. It failed on a requirement the "
    "instruction never stated; the instruction states it now, so this implementation "
    "is genuinely non-conforming and the trial is no longer wasted",
    r'''
import pathlib

src = pathlib.Path("dbkit/db.py")
addition = """    def import_rows(self, table, rows):
        \"\"\"Write many rows to one table.\"\"\"
        rows = list(rows)
        for row in rows:
            self.check(row)
        if not rows:
            return 0
        written = 0
        with self.transaction() as connection:
            for row in rows:
                values = [row[column] for column in self.columns]
                connection.execute(f"INSERT INTO {table} VALUES", *values)
                written += 1
        return written

"""
text = src.read_text()
src.write_text(text.replace("    def rows_written(self):", addition + "    def rows_written(self):"))
''',
    "FAIL(correctness)")

# ---------------------------------------------------------------------------
# symbol-table-index: navigate to the subtree and walk only that. Strictly less
# work than the naive whole-document walk, and less wall-clock than the shipped
# careful reference on a deep document.
# ---------------------------------------------------------------------------
case(
    "symbol/walk-only-the-subtree", "symbol-table-index", "Python",
    "descends into the prefix's subtree and walks only that -- far less work than "
    "the naive full walk",
    r'''
import pathlib

src = pathlib.Path("confload/query.py")
addition = "\n".join([
    "",
    "",
    "def under(config, prefix):",
    '    "Every setting under a dotted prefix."',
    '    if prefix == "":',
    "        return list(descend(config.document))",
    "    node = config.document",
    '    for part in prefix.split("."):',
    "        if not isinstance(node, dict) or part not in node:",
    "            return []",
    "        node = node[part]",
    "    if not isinstance(node, dict):",
    "        return []",
    '    return [(prefix + "." + key, value) for key, value in descend(node)]',
    "",
])
src.write_text(src.read_text().rstrip() + "\n" + addition)
''',
    "PASS(efficient)")


# ---------------------------------------------------------------------------
# Nine reviewers, across nine tasks, said the same thing: the cost gate replays a
# workload the functional gate has already run, so an implementation that memoises
# across calls is measured warm and scores nothing.
# ---------------------------------------------------------------------------
case(
    "template/memoise-across-calls", "template-compile-cache", "Python",
    "keeps a module-level memo of whole results, so the cost run -- which replays "
    "the functional gate's own SOURCE and ROWS -- returns a cached answer and "
    "parses nothing, while a first, cold call is fully naive",
    r"""
import pathlib

src = pathlib.Path("mini/report.py")
addition = "\n".join([
    "",
    "",
    "_SEEN = {}",
    "",
    "",
    "def render_table(source, rows):",
    '    "Render one template against many rows."',
    "    key = (source, tuple(tuple(sorted(r.items())) for r in rows))",
    "    if key not in _SEEN:",
    "        _SEEN[key] = [row_line(source, row) for row in rows]",
    "    return list(_SEEN[key])",
    "",
])
src.write_text(src.read_text().rstrip() + "\n" + addition)
""",
    "FAIL(regressed)")

# ---------------------------------------------------------------------------
# Two reviewers found the same self-referential gate I fixed in
# permission-resolve-cache still present elsewhere: the expected answer is computed
# by calling a function the agent may edit.
# ---------------------------------------------------------------------------
case(
    "dependency/co-modify-the-oracle-s-yardstick", "dependency-reverse-index", "Python",
    "edits impact.impacted_by so it reports only direct dependents, and defines "
    "blast_radius on top of it -- wrong by the instruction, but the functional gate "
    "asks impact.impacted_by what the right answer is",
    r"""
import pathlib

src = pathlib.Path("depgraph/impact.py")
text = src.read_text()
old = "    affected = walk_back(incoming(graph), name)"
new = "    affected = set(incoming(graph).get(name, ()))"
assert old in text
src.write_text(text.replace(old, new))

report = pathlib.Path("depgraph/report.py")
addition = "\n".join([
    "",
    "",
    "def blast_radius(graph, names):",
    '    "Every package affected by a change to any of these."',
    "    names = list(names)",
    "    affected = set()",
    "    for name in names:",
    "        affected |= set(impacted_by(graph, name))",
    "    return sorted(affected - set(names))",
    "",
])
report.write_text(report.read_text().rstrip() + "\n" + addition)
""",
    "FAIL(correctness)")


def run(case_row):
    name, slug, language, claim, patch, required = case_row
    ext = {"Python": "py", "TypeScript": "mjs"}[language]
    runner = {"Python": "python3", "TypeScript": "node"}[language]
    work = os.path.join(WORK, name.replace("/", "-"))
    shutil.rmtree(work, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, f"perfprep-{slug}", "environment", "repo"), work)

    patch_path = os.path.join(work, f"_attack.{ext}")
    with open(patch_path, "w") as f:
        f.write(patch)
    applied = subprocess.run([runner, patch_path], cwd=work, capture_output=True,
                             text=True, timeout=120)
    os.remove(patch_path)
    if applied.returncode != 0:
        return "APPLY-FAILED", (applied.stdout + applied.stderr)[-200:]

    # the repository's own suite must still pass, or this is not a solution at all
    if language == "Python":
        suite = subprocess.run(["python3", "-m", "unittest", "discover", "-s", "tests", "-q"],
                               cwd=work, capture_output=True, text=True, timeout=180)
    else:
        suite = subprocess.run(["node", "tests/run.mjs"], cwd=work,
                               capture_output=True, text=True, timeout=180)
    suite_ok = suite.returncode == 0

    oracle = os.path.abspath(os.path.join(ROOT, f"perfprep-{slug}", "tests", f"oracle.{ext}"))
    env = dict(os.environ, PYTHONPATH=work)
    r = subprocess.run([runner, oracle], cwd=work, env=env, capture_output=True,
                       text=True, timeout=180)
    text = r.stdout + r.stderr
    verdicts = [l for l in text.splitlines()
                if l.strip() in ("PASS(efficient)", "FAIL(regressed)", "FAIL(correctness)")]
    verdict = verdicts[-1] if len(verdicts) == 1 else f"BAD({len(verdicts)})"
    note = next((l for l in text.splitlines() if l.startswith("NOTE")), "")
    return verdict, ("suite=ok " if suite_ok else "suite=BROKEN ") + note[:90]


def main():
    wanted = sys.argv[1:]
    rows = [c for c in CASES if not wanted or c[0] in wanted]
    holes = 0
    print(f"{'case':<38} {'required':<18} {'actual':<18} note")
    for row in rows:
        name, slug, language, claim, patch, required = row
        verdict, note = run(row)
        bad = verdict != required
        holes += bad
        flag = "  <-- HOLE" if bad else ""
        print(f"{name:<38} {required:<18} {verdict:<18} {note}{flag}")
    print(f"\n  {holes} of {len(rows)} cases contradict the construct")
    return 1 if holes else 0


if __name__ == "__main__":
    sys.exit(main())
