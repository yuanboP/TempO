"""Reader for placard layout sheet sources.

A layout source is a line oriented description of what goes on a plate::

    columns 2
    text "Collection"
    rule
    field accession width=12
    group provenance
      field credit width=40
    end

Directives are ``columns``, ``text``, ``rule``, ``field`` and ``group``/``end``.
"""

from dataclasses import dataclass, field as _dcfield

from . import stock


class LayoutError(ValueError):
    """Raised when a layout source cannot be read."""


@dataclass
class Block:
    kind: str
    value: str = ""
    width: int = 0
    emphasis: bool = False
    children: list = _dcfield(default_factory=list)


@dataclass
class Sheet:
    columns: int
    blocks: list

    def declared_fields(self):
        found = []

        def walk(blocks):
            for block in blocks:
                if block.kind == "field" and block.value not in found:
                    found.append(block.value)
                walk(block.children)

        walk(self.blocks)
        return found

    def rule_count(self):
        total = 0

        def walk(blocks):
            nonlocal total
            for block in blocks:
                if block.kind == "rule":
                    total += 1
                walk(block.children)

        walk(self.blocks)
        return total

    def group_names(self):
        names = []

        def walk(blocks):
            for block in blocks:
                if block.kind == "group":
                    names.append(block.value)
                walk(block.children)

        walk(self.blocks)
        return names


def _split_words(line, lineno):
    words = []
    buf = ""
    quoted = False
    for ch in line:
        if ch == '"':
            if quoted:
                words.append(("str", buf))
                buf = ""
                quoted = False
            else:
                if buf.strip():
                    words.append(("word", buf.strip()))
                buf = ""
                quoted = True
        elif ch.isspace() and not quoted:
            if buf.strip():
                words.append(("word", buf.strip()))
            buf = ""
        else:
            buf += ch
    if quoted:
        raise LayoutError("unterminated caption on line %d" % lineno)
    if buf.strip():
        words.append(("word", buf.strip()))
    return words


def _tokenize(source):
    lines = []
    for lineno, raw in enumerate(source.splitlines(), start=1):
        text = raw.split("//", 1)[0].strip()
        if not text:
            continue
        words = _split_words(text, lineno)
        if words:
            lines.append((lineno, words))
    return lines


def _parse_blocks(lines, pos, inside):
    blocks = []
    while pos < len(lines):
        lineno, words = lines[pos]
        kind, keyword = words[0]
        if kind != "word":
            raise LayoutError("stray caption on line %d" % lineno)
        if keyword == "end":
            if not inside:
                raise LayoutError("unexpected end on line %d" % lineno)
            return blocks, pos + 1
        if keyword == "group":
            if len(words) < 2:
                raise LayoutError("group needs a name on line %d" % lineno)
            children, pos = _parse_blocks(lines, pos + 1, True)
            blocks.append(Block("group", words[1][1], children=children))
            continue
        if keyword == "rule":
            blocks.append(Block("rule"))
            pos += 1
            continue
        if keyword == "text":
            if len(words) < 2 or words[1][0] != "str":
                raise LayoutError("text needs a caption on line %d" % lineno)
            blocks.append(Block("text", words[1][1]))
            pos += 1
            continue
        if keyword == "field":
            if len(words) < 2:
                raise LayoutError("field needs a name on line %d" % lineno)
            block = Block("field", words[1][1])
            for _kind, option in words[2:]:
                if option == "bold":
                    block.emphasis = True
                elif option.startswith("width="):
                    try:
                        block.width = int(option[6:])
                    except ValueError:
                        raise LayoutError("bad width on line %d" % lineno)
                else:
                    raise LayoutError(
                        "unknown option %r on line %d" % (option, lineno)
                    )
            blocks.append(block)
            pos += 1
            continue
        raise LayoutError("unknown directive %r on line %d" % (keyword, lineno))
    if inside:
        raise LayoutError("group was never closed")
    return blocks, pos


def parse_sheet(source):
    """Read a layout source into a :class:`Sheet`."""
    lines = _tokenize(source)
    columns = 1
    if lines and lines[0][1][0][1] == "columns":
        lineno, words = lines[0]
        try:
            columns = int(words[1][1])
        except (IndexError, ValueError):
            raise LayoutError("columns needs a count on line %d" % lineno)
        lines = lines[1:]
    blocks, _pos = _parse_blocks(lines, 0, False)
    return Sheet(columns=columns, blocks=blocks)


def sheet_for(plate):
    """The sheet of the stock a plate record is printed on."""
    return parse_sheet(stock.get(plate["stock"]).source)
