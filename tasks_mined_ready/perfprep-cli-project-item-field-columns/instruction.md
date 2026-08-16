# Project item field columns

Extend `gh project item-list` so callers can add project fields as extra table columns.

- Add repeatable `--field <name>` and `--field-id <id>` flags.
- Resolve field names case-insensitively and field IDs exactly.
- Preserve the order in which selected fields are supplied and use each field's name as its column heading.
- Render each item's selected field values as readable, single-line table cells. Multi-value fields should be comma-separated, and an item without a value should have an empty cell.
- Support fields throughout the project's complete field list, including projects whose fields span multiple pages.
- Return actionable errors for unknown or ambiguous fields.
- Reject using `--field` together with `--field-id`.
- Reject using either field-selection flag with `--format`.
- Keep existing behavior unchanged when no extra fields are requested.
