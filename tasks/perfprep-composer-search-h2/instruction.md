Add a `composer search --only-vendor` (`-O`) mode that returns unique vendor/organization names and cannot be combined with `--only-name`.

Keep name-only and vendor-only repository searches regex-capable for API callers, but treat text entered through the CLI literally by escaping regular-expression metacharacters before calling the repository API. Full-text searches must also treat query text literally.

Update the public repository search API contract and the CLI documentation for the new mode and its result shape. Preserve existing search behavior outside these changes.


---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
