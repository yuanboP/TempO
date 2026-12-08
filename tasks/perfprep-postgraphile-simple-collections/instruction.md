Add a `--simple-collections` CLI option with the values `omit`, `both`, and `only`.

- `omit` must remain the default and expose Relay connection-style collections.
- `only` must expose list-style collections without the Relay connection fields.
- `both` must expose both forms.
- Pass the selected value through the library options used to build the schema.
- Add the corresponding public option type.
- Cover the CLI behavior with tests.
