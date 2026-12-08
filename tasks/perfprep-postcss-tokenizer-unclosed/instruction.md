Update the tokenizer so a custom syntax parser can request that one `nextToken()` call tolerate an unclosed quoted string, `/*` block comment, or unquoted `url(` bracket.

`nextToken({ ignoreUnclosed: true })` must suppress an unclosed error only for that call. A later `nextToken()` call without the option must use the normal error behavior. Calling `nextToken()` with no arguments must remain unchanged, and the tokenizer-level `{ ignoreErrors: true }` option must continue to work as before.

Keep all existing tokenizer behavior and token formats compatible.
