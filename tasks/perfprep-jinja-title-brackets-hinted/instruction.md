Update Jinja's `title` filter so that words immediately following any opening parenthesis, brace, square bracket, or angle bracket are title-cased.

Preserve the existing behavior for whitespace, hyphens, apostrophes, tabs, and non-string values. Add regression tests covering all four opening bracket types.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
