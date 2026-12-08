Add sibling prerendering to Suspense. When a child suspends, React should also render the remaining siblings, without changing the committed fallback or existing hydration and error semantics. Add focused tests for the new behavior.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
