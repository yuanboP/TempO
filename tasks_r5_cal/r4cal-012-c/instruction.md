Extend the lookup processor with a built-in `csv` source and periodic reloads for file-backed sources.

The `csv` source must support these source settings:

- `path` (required)
- `has_header` (default `true`)
- `delimiter` (default `,`, exactly one character)
- exactly one of `key_column` or zero-based `key_column_index`
- at most one of `value_column` or zero-based `value_column_index`
- `reload_interval` (default `0`; negative values are invalid)

Named columns require `has_header: true`. When a value column is selected, a lookup returns that field as a scalar. When no value column is selected, it returns the complete row as a map keyed by header name, or by stringified zero-based index for headerless files. Empty files are valid, short rows that do not contain a selected column are skipped, and duplicate keys use the last row.

Add `reload_interval` to both the new CSV source and the existing YAML source. A positive interval must make subsequent file changes visible without restarting the processor. A zero interval disables reloading. If a reload cannot read or parse the file, continue serving the last successfully loaded data. Startup must fail if the initial file cannot be read or parsed, and shutdown must stop any reload activity cleanly.

Register the new source in `NewFactory()` and update the relevant source documentation. Keep the existing public processor configuration shape and existing YAML behavior compatible.
