# Typed variables for `ext.generate`

Update Cement's `ext.generate` extension so template authors define conditional behavior entirely through the top-level `variables` list. Stop reading or applying the legacy top-level `features` key.

Variables support these types:

- `string` (the default type), with existing `case` and `validate` behavior.
- `boolean`, whose defaults and rendered values are real booleans. Interactive input accepts `y`/`yes` and `n`/`no`.
- `choice`, with a non-empty `choices` list and a default contained in that list. A choice may be a scalar or a mapping with `value` and optional `prompt`.

A variable may declare `requires` as a list of variable names that must all resolve truthy, or as a mapping from variable names to conditions their resolved values must match.

Conditions are public YAML values with these meanings:

- A scalar performs equality comparison.
- A list matches when the resolved value is a member.
- A slash-delimited string such as `/^alpha/`, or `{regex: '^alpha'}`, performs a regular-expression search and only matches string values.

A variable may declare an `extend` list. Each rule has a `when` condition tested against that variable's resolved value and may contribute `exclude`, `ignore`, and `variables`. Apply every matching rule, not only the first. Resolve a matching rule's nested variables immediately and depth-first; never resolve nested variables from a nonmatching rule.

Prerequisites are order-independent, so a required variable may be declared later in the file. If a variable's requirements do not match, still render that variable using its own typed default, but do not apply any of its `extend` rules.

Raise `ValueError` for unknown prerequisites and invalid variable configurations, including invalid types, malformed `requires` or `extend` values, invalid typed defaults, non-string use of `case`/`validate`, and invalid choice definitions.

Preserve existing generation behavior for ordinary string variables, `exclude`, `ignore`, template copying, and `--defaults`.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
