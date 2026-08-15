Add a table sizer to quire/table.py: a function measure_columns(rows, font, size).

rows is a sequence of table rows, each row a sequence of cell strings; font is a
core font name such as "Helvetica"; size is the type size in points. Return a
list of floats with one entry per column: the width in points of the widest
cell text in that column, measured with the library's own font metrics. The
entries must follow the cells' order within the rows. If rows is empty, return
an empty list. If the rows do not all contain the same number of cells, raise
ValueError. The result should be usable directly as the col_widths argument to
grid_ops.
