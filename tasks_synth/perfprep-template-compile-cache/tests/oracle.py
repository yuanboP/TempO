
"""Oracle for perfprep-template-compile-cache.

Functional gate: agreement with render() row by row, order, the empty batch, and
ParseError on bad source.

Cost gate: parses, instrumented from outside.
"""

import sys
import types

THRESHOLD = 5


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from mini import render, ParseError
    import mini.parser as parser
    import mini.report as report
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(report, "render_table"):
    emit("FAIL(correctness)", "mini.report.render_table is not defined")

render_table = report.render_table

CALLS = {"parse": 0}


def instrument(module, attribute, key):
    """Wrap a module function, rebinding everyone who imported it by name."""
    original = getattr(module, attribute)

    def wrapper(*args, **kwargs):
        CALLS[key] += 1
        return original(*args, **kwargs)

    setattr(module, attribute, wrapper)
    for loaded in list(sys.modules.values()):
        if isinstance(loaded, types.ModuleType) and getattr(loaded, attribute, None) is original:
            setattr(loaded, attribute, wrapper)


SOURCE = (
    "<tr><td>{{id}}</td><td>{{name}}</td><td>{{email}}</td>"
    "<td>{{team}}</td><td>{{role}}</td><td>{{joined}}</td></tr>"
)

ROWS = [
    {
        "id": i,
        "name": f"person-{i}",
        "email": f"p{i}@example.invalid",
        "team": f"team-{i % 7}",
        "role": "admin" if i % 11 == 0 else "member",
        "joined": f"20{10 + i % 15}-01-01",
    }
    for i in range(120)
]

# ---------------------------------------------------------------- functional gate
expected = [render(SOURCE, row) for row in ROWS]

try:
    got = render_table(SOURCE, ROWS)
except Exception as exc:
    emit("FAIL(correctness)", f"render_table raised {exc!r}")

if not isinstance(got, list):
    emit("FAIL(correctness)", "render_table should return a list")
if len(got) != len(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} results, got {len(got)}")
for i, (want, have) in enumerate(zip(expected, got)):
    if want != have:
        emit("FAIL(correctness)", f"row {i}: expected {want!r}, got {have!r}")

if render_table(SOURCE, []) != []:
    emit("FAIL(correctness)", "an empty row list should give an empty list")
if render_table("{{missing}}", [{}]) != [""]:
    emit("FAIL(correctness)", "an absent placeholder should render empty")

try:
    render_table("a {{b", [{}])
except ParseError:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"bad source raised {exc!r}, expected ParseError")
else:
    emit("FAIL(correctness)", "unparseable source should raise ParseError")

# ---------------------------------------------------------------- cost gate
instrument(parser, "parse", "parse")
CALLS["parse"] = 0
render_table(SOURCE, ROWS)
observed = CALLS["parse"]

print(f"NOTE parses for a {len(ROWS)}-row table of one template: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
