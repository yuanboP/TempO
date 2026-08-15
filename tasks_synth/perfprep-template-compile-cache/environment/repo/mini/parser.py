
"""Turning template source into a node list."""


class ParseError(ValueError):
    """Raised when a template cannot be parsed."""


def parse(source):
    """Parse template source into a list of nodes."""
    nodes = []
    text = []
    i = 0
    while i < len(source):
        ch = source[i]
        if ch == "{" and source[i:i + 2] == "{{":
            end = source.find("}}", i + 2)
            if end == -1:
                raise ParseError("unclosed placeholder")
            if text:
                nodes.append(("text", "".join(text)))
                text = []
            nodes.append(("slot", source[i + 2:end].strip()))
            i = end + 2
            continue
        text.append(ch)
        i += 1
    if text:
        nodes.append(("text", "".join(text)))
    return nodes
