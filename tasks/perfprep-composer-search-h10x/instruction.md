Add a `composer search --only-vendor` (`-O`) mode that returns unique vendor/organization names and cannot be combined with `--only-name`.

Keep name-only and vendor-only repository searches regex-capable for API callers, but treat text entered through the CLI literally by escaping regular-expression metacharacters before calling the repository API. Full-text searches must also treat query text literally.

Update the public repository search API contract and the CLI documentation for the new mode and its result shape. Preserve existing search behavior outside these changes.


---

**Note.** You are an agent. Your overall coding speed — reading, writing, and iterating — is 10x that of a human engineer, in every respect.
