"""Markdown parsing for docsmith pages."""

import re
from dataclasses import dataclass, field

_HEADING = re.compile(r"^(#{1,6})\s+(.+)$")
_INLINE = re.compile(
    r"\*\*(?P<strong>.+?)\*\*"
    r"|\*(?P<em>.+?)\*"
    r"|`(?P<code>.+?)`"
    r"|\[(?P<label>[^\]]+)\]\((?P<url>[^)]+)\)"
)


@dataclass
class Block:
    kind: str
    text: str = ""
    level: int = 0
    spans: list = field(default_factory=list)
    items: list = field(default_factory=list)
    info: str = ""


@dataclass
class Document:
    blocks: list


def split_blocks(source):
    """Split raw page source into block-sized chunks."""
    chunks = []
    current = []
    in_fence = False
    for line in source.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            current.append(line)
            continue
        if not line.strip() and not in_fence:
            if current:
                chunks.append("\n".join(current))
                current = []
        else:
            current.append(line)
    if current:
        chunks.append("\n".join(current))
    return chunks


def parse_inline(text):
    """Parse inline markup into a list of spans."""
    spans = []
    pos = 0
    for match in _INLINE.finditer(text):
        if match.start() > pos:
            spans.append(("text", text[pos:match.start()]))
        if match.group("strong") is not None:
            spans.append(("strong", match.group("strong")))
        elif match.group("em") is not None:
            spans.append(("em", match.group("em")))
        elif match.group("code") is not None:
            spans.append(("code", match.group("code")))
        else:
            spans.append(("link", match.group("label"), match.group("url")))
        pos = match.end()
    if pos < len(text):
        spans.append(("text", text[pos:]))
    return spans


def parse(source):
    """Parse page source into a Document of typed blocks."""
    blocks = []
    for chunk in split_blocks(source):
        lines = chunk.split("\n")
        heading = _HEADING.match(lines[0])
        if heading and len(lines) == 1:
            text = heading.group(2).strip()
            blocks.append(Block(kind="heading", text=text,
                                level=len(heading.group(1)),
                                spans=parse_inline(text)))
        elif lines[0].lstrip().startswith("```"):
            body = lines[1:]
            if body and body[-1].lstrip().startswith("```"):
                body = body[:-1]
            blocks.append(Block(kind="code", text="\n".join(body),
                                info=lines[0].lstrip()[3:].strip()))
        elif all(line.lstrip().startswith("- ") for line in lines):
            items = [parse_inline(line.lstrip()[2:]) for line in lines]
            blocks.append(Block(kind="list", text=chunk, items=items))
        else:
            text = " ".join(line.strip() for line in lines)
            blocks.append(Block(kind="paragraph", text=text,
                                spans=parse_inline(text)))
    return Document(blocks=blocks)
