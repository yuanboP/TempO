"""Standard reports run over a coded survey wave."""

from .models import AnswerCount, CrosstabCell, TopAnswer


def answer_counts(table, column):
    """How many rows fall under each canonical label of `column`."""
    codes, levels = table.factorize(column)
    tallies = [0] * len(levels)
    for code in codes:
        tallies[code] += 1
    return [AnswerCount(levels[i], tallies[i]) for i in range(len(levels))]


def crosstab(table, row_column, column_column):
    """Row counts for every pair of labels seen across two columns."""
    row_codes, row_levels = table.factorize(row_column)
    col_codes, col_levels = table.factorize(column_column)
    grid = [[0] * len(col_levels) for _ in range(len(row_levels))]
    for row_code, col_code in zip(row_codes, col_codes):
        grid[row_code][col_code] += 1
    cells = []
    for i, row_label in enumerate(row_levels):
        for j, col_label in enumerate(col_levels):
            cells.append(CrosstabCell(row_label, col_label, grid[i][j]))
    return cells


def top_answers(table, column, limit=5):
    """The most common labels in `column`, richest first."""
    codes, levels = table.factorize(column)
    tallies = [0] * len(levels)
    for code in codes:
        tallies[code] += 1
    total = len(codes)
    ranked = sorted(range(len(levels)), key=lambda i: (-tallies[i], levels[i]))
    out = []
    for i in ranked[:limit]:
        share = tallies[i] / total if total else 0.0
        out.append(TopAnswer(levels[i], tallies[i], share))
    return out


def label_column(table, column):
    """The canonical label of every row of `column`, in table order."""
    codes, levels = table.factorize(column)
    return [levels[code] for code in codes]


def distinct_labels(table, column):
    """Every canonical label present in `column`, first seen first."""
    _, levels = table.factorize(column)
    return list(levels)
