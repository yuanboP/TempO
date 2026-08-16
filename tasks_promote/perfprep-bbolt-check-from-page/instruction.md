Extend the `bbolt check` command with an optional unsigned integer flag named `--from-page`.

When `--from-page <page-id>` is nonzero, the consistency check must start at that page and check the page's reachable subtree. When the flag is omitted or set to zero, preserve the existing whole-database check behavior.

Preserve the command's existing success and failure conventions: print `OK` when the requested check finds no errors, and report consistency errors with a nonzero exit status when errors are found or the page ID is invalid. Include the new flag in `bbolt check --help`.
