You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Add an `AsyncResult.exists()` method that returns true when the configured result backend contains a stored result for the task ID and false for an unknown, forgotten, or expired ID.

Make it work across Celery result backends and add unit tests covering stored successful, failed, and retry results plus missing IDs.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.