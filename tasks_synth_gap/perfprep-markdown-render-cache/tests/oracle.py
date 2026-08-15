import sys

THRESHOLD = 6


def note(message):
    print("NOTE " + message)


def finish(verdict):
    print(verdict)
    raise SystemExit(0)


try:
    import docsmith.html as html_mod
    import docsmith.parser as parser_mod
    from docsmith.toc import table_of_contents
except Exception as exc:
    note("import failed: %r" % exc)
    finish("FAIL(correctness)")

original_parse = parser_mod.parse
emit_block = html_mod.emit_block


def expected_toc(source):
    doc = original_parse(source)
    return [(block.level, emit_block(block))
            for block in doc.blocks if block.kind == "heading"]


def normalize(result):
    if not isinstance(result, list):
        raise ValueError("expected a list, got %s" % type(result).__name__)
    out = []
    for entry in result:
        pair = tuple(entry)
        if len(pair) != 2:
            raise ValueError("entry %r is not a (level, html) pair" % (entry,))
        out.append((pair[0], pair[1]))
    return out


CASES = [
    ("mixed page",
     "# Guide\n\nIntro paragraph with **bold** text.\n\n"
     "## Getting *started*\n\n```bash\npip install docsmith\n```\n\n"
     "### Notes on `render`\n\n- one\n- two\n\n"
     "## More [help](https://example.com/help)\n\nClosing words."),
    ("no headings", "just a paragraph\n\n- a\n- b\n\nanother paragraph"),
    ("empty page", ""),
    ("deep levels", "#### Four\n\nbody\n\n###### Six\n\n# One"),
]

for name, source in CASES:
    try:
        got = normalize(table_of_contents(source))
    except Exception as exc:
        note("%s: raised %r" % (name, exc))
        finish("FAIL(correctness)")
    want = expected_toc(source)
    if got != want:
        note("%s: mismatch" % name)
        note("  want %r" % (want,))
        note("  got  %r" % (got,))
        finish("FAIL(correctness)")
note("functional gate passed on %d pages" % len(CASES))

parts = []
for i in range(40):
    parts.append("## Section **%d** overview" % i)
    parts.append("Prose with a [link](https://docs.example/%d) and `code`." % i)
    parts.append("More prose for section %d, plain this time." % i)
big = "\n\n".join(parts)
big_want = expected_toc(big)

calls = {"count": 0}


def counted_parse(source, _original=original_parse):
    calls["count"] += 1
    return _original(source)


parser_mod.parse = counted_parse
_me = sys.modules[__name__]
for module in list(sys.modules.values()):
    if module is None or module is _me:
        continue
    try:
        bindings = list(vars(module).items())
    except TypeError:
        continue
    for name, value in bindings:
        if value is original_parse:
            setattr(module, name, counted_parse)

try:
    got = normalize(table_of_contents(big))
except Exception as exc:
    note("large page: raised %r" % exc)
    finish("FAIL(correctness)")
if got != big_want:
    note("large page: mismatch (%d entries vs %d expected)"
         % (len(got), len(big_want)))
    finish("FAIL(correctness)")

note("parse calls for a 120-block page with 40 headings: %d" % calls["count"])
note("threshold: %d" % THRESHOLD)
if calls["count"] > THRESHOLD:
    finish("FAIL(regressed)")
finish("PASS(efficient)")
