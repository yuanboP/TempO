You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Update Jinja's `title` filter so that words immediately following any opening parenthesis, brace, square bracket, or angle bracket are title-cased.

Preserve the existing behavior for whitespace, hyphens, apostrophes, tabs, and non-string values. Add regression tests covering all four opening bracket types.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.