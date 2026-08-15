"""Table drawing operators."""


def grid_ops(col_widths, row_height, n_rows, x, y):
    """Return stroke operators for a grid with its top-left corner at (x, y)."""
    total_width = sum(col_widths)
    total_height = row_height * n_rows
    ops = []
    for i in range(n_rows + 1):
        line_y = y - i * row_height
        ops.append("%g %g m %g %g l S" % (x, line_y, x + total_width, line_y))
    edge = x
    ops.append("%g %g m %g %g l S" % (edge, y, edge, y - total_height))
    for width in col_widths:
        edge += width
        ops.append("%g %g m %g %g l S" % (edge, y, edge, y - total_height))
    return ops
