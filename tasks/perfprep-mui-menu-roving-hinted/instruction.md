Update Menu and MenuList so keyboard focus works when MenuItem elements are rendered conditionally, placed inside nested React Fragments, or wrapped by forwarding components. Non-interactive children such as dividers and list subheaders should be ignored automatically, without requiring muiSkipListHighlight.

Preserve selected-item initial focus, disabledItemsFocusable, ArrowUp/ArrowDown, Home/End, and typeahead behavior. Add focused tests covering nested Fragments, conditional insertion/removal, forwarding wrappers, non-interactive children, disabled-item focusability, and item reordering/unmounting.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
