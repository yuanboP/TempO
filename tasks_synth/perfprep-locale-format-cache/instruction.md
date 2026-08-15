Add a table formatter to the report module.

`fmtlocale.report` can already render a total line, a share line and a size line.
Add a function

    format_table(locale, rows)

where `rows` is a list of rows and each row is a list of `(kind, value)` pairs. It
returns a list of rows of formatted strings, in the same order, with each cell
formatted for `locale` exactly as `format_value(locale, kind, value)` would format
it.

Rows may have different lengths and the same kind may appear in many rows. An empty
table returns an empty list, and an empty row returns an empty row. A cell with a
kind the package cannot format raises `UnknownKind`.

Add `format_table` to `fmtlocale.report` only. Leave `fmtlocale.api`,
`fmtlocale.patterns` and `fmtlocale.locales` exactly as they are, and keep the
existing test suite passing.
