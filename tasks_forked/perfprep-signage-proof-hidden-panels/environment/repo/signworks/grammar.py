"""Reader for stencil text.

A stencil describes one sheet of a wayfinding sign as a stack of panels::

    sheet "Atrium North"
    panel crest width=34
      line "{campus}" case=upper align=center
      rule glyph=~

Blank lines and ``#`` comments are ignored.  Attribute values are kept as
strings; the renderer decides what they mean.
"""

import re

from .errors import StencilSyntaxError

_SLOT = re.compile(r"\{([a-z][a-z0-9_]*)\}")


class Rule(object):
    """A horizontal divider drawn across the panel."""

    kind = "rule"

    def __init__(self, attrs):
        self.attrs = dict(attrs)

    def __repr__(self):
        return "Rule(%r)" % (self.attrs,)


class TextLine(object):
    """A line of copy with zero or more ``{slot}`` placeholders."""

    kind = "line"

    def __init__(self, template, attrs):
        self.template = template
        self.attrs = dict(attrs)
        self.slots = tuple(_SLOT.findall(template))

    def __repr__(self):
        return "TextLine(%r)" % (self.template,)


class Panel(object):
    """A named block of items inside a sheet."""

    def __init__(self, name, attrs, items):
        self.name = name
        self.attrs = dict(attrs)
        self.items = tuple(items)

    def __repr__(self):
        return "Panel(%r, %d items)" % (self.name, len(self.items))


class Sheet(object):
    """The whole parsed stencil."""

    def __init__(self, title, panels):
        self.title = title
        self.panels = tuple(panels)

    def __repr__(self):
        return "Sheet(%r, %d panels)" % (self.title, len(self.panels))


def _split_tokens(line):
    tokens = []
    buf = []
    quoted = False
    for ch in line:
        if ch == '"':
            quoted = not quoted
            buf.append(ch)
            continue
        if ch == "#" and not quoted:
            break
        if ch.isspace() and not quoted:
            if buf:
                tokens.append("".join(buf))
                buf = []
            continue
        buf.append(ch)
    if quoted:
        raise StencilSyntaxError("unbalanced quote: %s" % line.strip())
    if buf:
        tokens.append("".join(buf))
    return tokens


def _scan(text):
    rows = []
    for number, raw in enumerate(text.splitlines(), start=1):
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(raw) - len(raw.lstrip(" "))
        tokens = _split_tokens(raw)
        if not tokens:
            continue
        rows.append((number, indent, tokens))
    return rows


def _unquote(token, number):
    if len(token) >= 2 and token.startswith('"') and token.endswith('"'):
        return token[1:-1]
    raise StencilSyntaxError("line %d: expected quoted text, got %r" % (number, token))


def _attrs(tokens, number):
    pairs = {}
    for token in tokens:
        if "=" not in token:
            raise StencilSyntaxError("line %d: expected key=value, got %r" % (number, token))
        key, _, value = token.partition("=")
        if not key:
            raise StencilSyntaxError("line %d: empty attribute name" % number)
        if len(value) >= 2 and value.startswith('"') and value.endswith('"'):
            value = value[1:-1]
        pairs[key] = value
    return pairs


def _assemble(rows):
    title = ""
    panels = []
    current_name = None
    current_attrs = {}
    current_items = []
    open_panel = False

    def close():
        if open_panel:
            panels.append(Panel(current_name, current_attrs, current_items))

    for number, indent, tokens in rows:
        head = tokens[0]
        if head == "sheet":
            if len(tokens) < 2:
                raise StencilSyntaxError("line %d: sheet needs a title" % number)
            title = _unquote(tokens[1], number)
        elif head == "panel":
            if len(tokens) < 2:
                raise StencilSyntaxError("line %d: panel needs a name" % number)
            close()
            current_name = tokens[1]
            current_attrs = _attrs(tokens[2:], number)
            current_items = []
            open_panel = True
        elif head == "line":
            if not open_panel:
                raise StencilSyntaxError("line %d: line outside a panel" % number)
            if len(tokens) < 2:
                raise StencilSyntaxError("line %d: line needs text" % number)
            current_items.append(TextLine(_unquote(tokens[1], number), _attrs(tokens[2:], number)))
        elif head == "rule":
            if not open_panel:
                raise StencilSyntaxError("line %d: rule outside a panel" % number)
            current_items.append(Rule(_attrs(tokens[1:], number)))
        else:
            raise StencilSyntaxError("line %d: unknown directive %r" % (number, head))
    close()
    return title, panels


def parse_stencil(text):
    """Read stencil text and return a :class:`Sheet`."""
    title, panels = _assemble(_scan(text))
    seen = set()
    for panel in panels:
        if panel.name in seen:
            raise StencilSyntaxError("duplicate panel %r" % panel.name)
        seen.add(panel.name)
    return Sheet(title, panels)


def slot_names(sheet):
    """Every slot referenced anywhere in ``sheet``, in sorted order."""
    found = set()
    for panel in sheet.panels:
        for item in panel.items:
            found.update(getattr(item, "slots", ()))
    return tuple(sorted(found))
