"""Text catalogs of named lay diagrams."""

from __future__ import annotations

from typing import List, Tuple


def parse_catalog(text: str) -> List[Tuple[str, str]]:
    """Parse `name|diagram` lines. Blank lines and `#` comments are skipped."""
    rows: List[Tuple[str, str]] = []
    for index, line in enumerate(str(text).splitlines(), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if "|" not in stripped:
            raise ValueError("line %d: expected name|diagram" % index)
        name, diagram = stripped.split("|", 1)
        name = name.strip()
        diagram = diagram.strip()
        if not name or not diagram:
            raise ValueError("line %d: empty field" % index)
        rows.append((name, diagram))
    return rows
