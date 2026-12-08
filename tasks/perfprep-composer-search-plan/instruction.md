You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Add a `composer search --only-vendor` (`-O`) mode that returns unique vendor/organization names and cannot be combined with `--only-name`.

Keep name-only and vendor-only repository searches regex-capable for API callers, but treat text entered through the CLI literally by escaping regular-expression metacharacters before calling the repository API. Full-text searches must also treat query text literally.

Update the public repository search API contract and the CLI documentation for the new mode and its result shape. Preserve existing search behavior outside these changes.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.