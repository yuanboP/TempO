Update Jinja's `title` filter so that words immediately following any opening parenthesis, brace, square bracket, or angle bracket are title-cased.

Preserve the existing behavior for whitespace, hyphens, apostrophes, tabs, and non-string values. Add regression tests covering all four opening bracket types.


---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
