"Season reporting for orchard blocks."

from __future__ import annotations

from .grading import row_ranking, yield_bands


def harvest_report(blocks):
    report = []
    for block in blocks:
        report.append(
            {
                "block": block.key,
                "name": block.name,
                "trees": block.tree_count(),
                "bands": yield_bands(block),
                "rows": row_ranking(block),
            }
        )
    return report
