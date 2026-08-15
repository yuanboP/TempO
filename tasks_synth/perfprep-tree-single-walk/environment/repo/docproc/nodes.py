
"""The document tree."""


class Node:
    """A node with a kind, some text and children."""

    def __init__(self, kind, text="", children=None):
        self.kind = kind
        self.text = text
        self.children = list(children or ())

    def __repr__(self):
        return f"Node({self.kind!r}, {self.text!r})"


def visit(node, fn):
    """Walk the tree depth-first, calling fn on every node."""
    fn(node)
    for child in node.children:
        visit(child, fn)


def parse(lines):
    """Build a tree from '# text' headings and plain text."""
    root = Node("document")
    stack = [(0, root)]
    for line in lines:
        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            node = Node("heading", line.lstrip("#").strip())
            while stack and stack[-1][0] >= level:
                stack.pop()
            parent = stack[-1][1] if stack else root
            parent.children.append(node)
            stack.append((level, node))
        elif line.strip():
            parent = stack[-1][1] if stack else root
            parent.children.append(Node("text", line.strip()))
    return root
