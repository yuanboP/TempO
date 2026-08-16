Add a `locate-definition` command to Strawberry's installed CLI.

The command is invoked as:

```console
strawberry locate-definition MODULE:SCHEMA SYMBOL [--app-dir DIRECTORY]
```

`MODULE:SCHEMA` identifies a Strawberry schema using the same import and `--app-dir` conventions as the existing CLI commands. `SYMBOL` is either a GraphQL type name such as `User`, or a GraphQL type and field name such as `User.displayName`.

When the definition is found, print its Python source location as `path:line:column` and exit successfully. Field names are GraphQL-facing names, so the command must honor the schema's name-conversion configuration. Definitions backed by classes, fields or resolver methods, enums, scalars, and unions should be locatable. If the symbol cannot be located, report that fact on stderr and exit nonzero.

Integrate the command with the existing `strawberry` executable and follow the project's existing CLI style.
