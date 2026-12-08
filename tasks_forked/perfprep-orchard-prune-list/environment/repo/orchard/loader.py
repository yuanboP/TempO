"""Deterministic sample orchard used by the reporting tools."""

from __future__ import annotations

from .model import Block, Row, Tree

BLOCK_SPECS = (
    ("north-hollow", "North Hollow", 65.0, 6, 8, 0.93, 11731),
    ("mill-terrace", "Mill Terrace", 60.0, 6, 8, 0.88, 27407),
)


def _steps(seed, count):
    value = seed
    out = []
    for _ in range(count):
        value = (value * 1103515245 + 12345) % 2147483648
        out.append(value)
    return out


def build_block(key, name, threshold, row_count, per_row, aspect, seed):
    draws = _steps(seed, row_count * per_row * 2)
    rows = []
    cursor = 0
    for r in range(row_count):
        trees = []
        for p in range(per_row):
            vigour = 1.0 + (draws[cursor] % 900) / 1000.0
            age = 4 + (draws[cursor + 1] % 17)
            cursor += 2
            trees.append(
                Tree(id="%s-r%d-t%02d" % (key, r, p), position=p, vigour=round(vigour, 3), age=age)
            )
        rows.append(Row(index=r, aspect=round(aspect + r * 0.011, 4), trees=trees))
    return Block(key=key, name=name, prune_threshold=threshold, rows=rows)


def sample_orchard():
    return [build_block(*spec) for spec in BLOCK_SPECS]
