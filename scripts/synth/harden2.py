"""Cut the authored repositories down to what a real one says about itself.

The first hardening pass deleted the worst sentences and left the rest, which was
not enough: what remained still instructed the agent outright.

    "compile_template memoises on the source text ... render goes through it;
     anything else that needs a node list should too."
    "Resolutions are memoised per (directory, specifier) ... go through resolve(),
     never through resolveFrom()."

No repository documents itself that way. Real modules carry a title line and
terse signatures; the reason a helper exists is something you infer from the code,
which is exactly the inference under test.

This pass, over the REPO literals in scripts/synth/t*.py only:

  1. truncates every docstring and header comment to its first line
  2. deletes standalone comment lines inside function bodies
  3. replaces first lines that are themselves the answer

The mechanism itself is untouched, so the careful solution stays derivable and the
task stays dual.

    python3 scripts/synth/harden2.py [--dry-run]
"""
from __future__ import annotations

import glob
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))

REPO_SPAN = re.compile(r'^REPO\["([^"]+)"\] = (\'\'\'|""")\n(.*?)^\2\n',
                       re.MULTILINE | re.DOTALL)

# Title lines that give the mechanism away on their own.
TITLE_REWRITES = {
    '"""A small region atlas with geometry derived once, at load."""':
        '"""A region atlas."""',
    '"""A small CSV analyser built around a single pass."""':
        '"""A CSV analyser."""',
    '"""A small configuration loader with a flattened key index."""':
        '"""A configuration loader."""',
    '"""A small HTTP router with a segment index."""':
        '"""An HTTP router."""',
    '"""The cumulative weight table."""':
        '"""Weight tables."""',
    '"""A small database access helper."""':
        '"""A database access helper."""',
    '// The syntax tree and the one way to walk it.':
        '// The syntax tree.',
    '"A file watcher with watchers indexed by extension."':
        '"A file watcher."',
    '"A small HTTP wrapper with per-host keep-alive agents."':
        '"An HTTP wrapper."',
    '"A small buffered metrics client."':
        '"A metrics client."',
    '"A small JSON shape validator with a compile cache."':
        '"A JSON shape validator."',
    '"A small renderer with a batched write queue."':
        '"A renderer."',
    '"A module resolver with a resolution cache."':
        '"A module resolver."',
    '"A small grid layout with precomputed column offsets."':
        '"A grid layout."',
    '"A small single-pass linter."':
        '"A linter."',
    '"A small tagged serialisation registry."':
        '"A tagged serialisation registry."',
}


def first_line_of_docstrings(body: str) -> tuple[str, int]:
    """Truncate every triple-quoted docstring to its first line."""
    cut = 0

    def shrink(match):
        nonlocal cut
        indent, quote, inner = match.group(1), match.group(2), match.group(3)
        lines = [l for l in inner.split("\n")]
        first = lines[0].strip()
        if len(lines) == 1 or not any(l.strip() for l in lines[1:]):
            return match.group(0)
        cut += 1
        if not first:
            # a docstring that starts on the second line: take that line instead
            first = next((l.strip() for l in lines if l.strip()), "")
        return f"{indent}{quote}{first}{quote}"

    pattern = re.compile(r'^([ \t]*)("""|\'\'\')(.*?)\2', re.DOTALL | re.MULTILINE)
    return pattern.sub(shrink, body), cut


def first_line_of_header_comment(body: str) -> tuple[str, int]:
    """Keep the first line of a leading // comment block, drop the rest."""
    lines = body.split("\n")
    out = []
    cut = 0
    i = 0
    while i < len(lines):
        if lines[i].strip().startswith("//"):
            block_start = i
            while i < len(lines) and (lines[i].strip().startswith("//")
                                      or lines[i].strip() == ""):
                if lines[i].strip() == "":
                    # a blank line ends the block unless the next line continues it
                    if i + 1 >= len(lines) or not lines[i + 1].strip().startswith("//"):
                        break
                i += 1
            block = lines[block_start:i]
            kept = block[0]
            if len(block) > 1:
                cut += 1
            out.append(kept)
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out), cut


def drop_inline_comments(body: str, is_python: bool) -> tuple[str, int]:
    """Delete standalone comment lines that sit inside a body."""
    marker = "#" if is_python else "//"
    lines = body.split("\n")
    out = []
    dropped = 0
    for line in lines:
        stripped = line.strip()
        indented = line.startswith((" ", "\t"))
        if indented and stripped.startswith(marker) and not stripped.startswith("#!"):
            dropped += 1
            continue
        out.append(line)
    return "\n".join(out), dropped


def harden(path: str, dry_run: bool) -> dict:
    source = open(path).read()
    original = source
    counts = {"docstrings": 0, "headers": 0, "inline": 0, "titles": 0}

    def transform(match):
        name, quote, body = match.group(1), match.group(2), match.group(3)
        is_python = name.endswith(".py")
        body, n1 = first_line_of_docstrings(body)
        body, n2 = first_line_of_header_comment(body)
        body, n3 = drop_inline_comments(body, is_python)
        counts["docstrings"] += n1
        counts["headers"] += n2
        counts["inline"] += n3
        body = re.sub(r"\n{3,}", "\n\n", body)
        return f'REPO["{name}"] = {quote}\n{body}{quote}\n'

    source = REPO_SPAN.sub(transform, source)

    for old, new in TITLE_REWRITES.items():
        if old in source:
            counts["titles"] += source.count(old)
            source = source.replace(old, new)

    if source != original and not dry_run:
        open(path, "w").write(source)
    counts["changed"] = source != original
    return counts


def main():
    dry_run = "--dry-run" in sys.argv
    totals = {"docstrings": 0, "headers": 0, "inline": 0, "titles": 0}
    for path in sorted(glob.glob(os.path.join(HERE, "t[0-9][0-9]_*.py"))):
        counts = harden(path, dry_run)
        if counts["changed"]:
            print(f"  {os.path.basename(path):42s} docstrings={counts['docstrings']:2d} "
                  f"headers={counts['headers']:2d} inline={counts['inline']:2d} "
                  f"titles={counts['titles']}")
        for key in totals:
            totals[key] += counts[key]
    print(f"\n  truncated {totals['docstrings']} docstrings and {totals['headers']} "
          f"header comments, dropped {totals['inline']} inline comments, "
          f"rewrote {totals['titles']} titles")
    if dry_run:
        print("  (dry run: nothing written)")


if __name__ == "__main__":
    main()
