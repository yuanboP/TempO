Work in `/workspace/sphinx`.

Make Python class-style cross-references in function annotations resolve to type aliases that Sphinx documents as Python data or attributes. Nitpicky builds must no longer warn that those aliases are missing, and generated signatures must link to the documented alias definitions. Preserve all existing Python cross-reference behavior.

Implement the change in the repository and run the relevant tests.



---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
