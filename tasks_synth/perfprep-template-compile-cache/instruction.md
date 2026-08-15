Add a table renderer to the report builder.

`mini.report` can already render a heading, repeat one rendered piece and render a
single table row. Add a function

    render_table(source, rows)

which renders `source` against each row and returns the results as a list, in the
same order as the input.

Each result must be exactly what `row_line(source, row)` returns for that row. An
empty row list returns an empty list. A template that cannot be parsed raises
`ParseError`.

Keep the existing functions unchanged and the existing test suite passing.
