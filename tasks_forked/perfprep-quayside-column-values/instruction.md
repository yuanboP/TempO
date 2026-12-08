Add a column report to the columns module.

`quayside.columns` can already find the column declared under a heading, list what is
declared to its left, and report how wide it prints. Add a function

    column_values(sheet, rows, headings)

which returns one dict per row, in the order the rows were given. Each dict maps every
requested heading to that row's cell, cast to the column's kind.

A heading the sheet does not declare raises `UnknownColumn`. A repeated heading
contributes one entry. An empty row list returns an empty list; an empty heading list
gives an empty dict per row.

Keep the existing functions unchanged and the existing test suite passing.
