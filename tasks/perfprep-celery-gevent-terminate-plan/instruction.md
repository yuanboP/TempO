You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Make revoking a running task with `terminate=True` work correctly when a Celery worker uses the gevent pool.

The running task must stop cleanly without raising `AttributeError`, and submitting work to the pool must continue to return its normal result handle. Keep the change focused and preserve existing behavior for other pool operations.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.