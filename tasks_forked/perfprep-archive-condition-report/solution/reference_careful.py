"""Reference implementation (careful). Run with python3 from the repo root."""

import io
import os

TARGET = os.path.join("stacks", "report.py")

HEAD = '''"""Reports printed for the reading room and the conservation lab."""

from dataclasses import dataclass

from .reader import ReelReader
'''

FEATURE = '''

@dataclass(frozen=True)
class ConditionRow:
    ref: str
    collection: str
    emulsion: str
    density: float
    grade: str


@dataclass(frozen=True)
class ConditionReport:
    rows: tuple
    flagged: int
    collections: tuple


def _grade(density):
    if density >= 0.85:
        return "sound"
    if density >= 0.60:
        return "watch"
    return "fading"


def condition_report(catalog, refs):
    """Condition of every accessioned reference on the worksheet REFS."""
    wanted = []
    marked = set()
    for ref in refs:
        if ref in marked:
            continue
        if catalog.record(ref) is None:
            continue
        marked.add(ref)
        wanted.append(ref)

    reader = ReelReader(catalog)
    rows = []
    for ref in wanted:
        record = catalog.record(ref)
        frame = reader.read_frame(ref)
        rows.append(
            ConditionRow(
                ref=ref,
                collection=record.collection,
                emulsion=frame.emulsion,
                density=frame.density,
                grade=_grade(frame.density),
            )
        )

    rows.sort(key=lambda row: (row.density, row.ref))
    return ConditionReport(
        rows=tuple(rows),
        flagged=sum(1 for row in rows if row.grade != "sound"),
        collections=tuple(sorted({row.collection for row in rows})),
    )


def condition_lines(report):
    """Render a condition report as plain text."""
    lines = ["%d flagged of %d" % (report.flagged, len(report.rows))]
    for row in report.rows:
        lines.append("  %-10s %-8s %-10s %.2f %s" % (
            row.ref, row.collection, row.emulsion, row.density, row.grade))
    return "\\n".join(lines)
'''


def main():
    with io.open(TARGET, encoding="utf-8") as handle:
        body = handle.read()
    marker = "from dataclasses import dataclass\n"
    tail = body.split(marker, 1)[1]
    with io.open(TARGET, "w", encoding="utf-8") as handle:
        handle.write(HEAD + tail.rstrip("\n") + "\n" + FEATURE)
    print("patched %s" % (TARGET,))


if __name__ == "__main__":
    main()
