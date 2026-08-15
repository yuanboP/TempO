"""Markdown export."""

import os

from .slugs import slugify


def to_markdown(note):
    """Render a note as a Markdown document."""
    lines = ["# " + note.title, ""]
    if note.tags:
        lines.append("Tags: " + ", ".join(sorted(note.tags)))
        lines.append("")
    if note.body:
        lines.append(note.body)
    return "\n".join(lines) + "\n"


def export_all(store, root):
    """Write every note under `root` as `<slug>-<id>.md` and return the paths."""
    paths = []
    for note in store.all():
        path = os.path.join(root, "%s-%d.md" % (slugify(note.title), note.id))
        with open(path, "w") as fh:
            fh.write(to_markdown(note))
        paths.append(path)
    return paths
