Add per-property style directives to Svelte elements.

Support `style:property={expression}`, quoted literal values, and shorthand `style:property` syntax in both DOM and SSR output. Style directives must coexist correctly with ordinary `style` attributes and spread attributes, including CSS custom properties. Expression-backed values must update when component state changes.

Update the documentation and add appropriate parser, compiler, SSR, and DOM runtime coverage. Preserve existing behavior and keep the full test suite passing.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
