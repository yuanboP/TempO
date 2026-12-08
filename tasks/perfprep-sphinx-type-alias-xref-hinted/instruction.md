Work in `/workspace/sphinx`.

Make Python class-style cross-references in function annotations resolve to type aliases that Sphinx documents as Python data or attributes. Nitpicky builds must no longer warn that those aliases are missing, and generated signatures must link to the documented alias definitions. Preserve all existing Python cross-reference behavior.

Implement the change in the repository and run the relevant tests.



---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
