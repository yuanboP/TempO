You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Extend `ibis.memtable` so it accepts a `pyarrow.dataset.Dataset` directly.

The resulting table expression must infer its schema from the dataset and behave like a normal Ibis table. In particular, supported backends such as DuckDB must be able to execute filters and aggregations over it.

Keep existing `ibis.memtable` inputs and backend behavior working. Implement the feature in the Ibis checkout at `/root/ibis`.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.