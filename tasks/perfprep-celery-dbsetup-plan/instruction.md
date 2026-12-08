You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
# Configurable eager setup for the database result backend

Add a boolean database-backend setting named `database_create_tables_at_setup`.

- Default the setting to `True`.
- When enabled, constructing a configured database result backend must ensure its result tables exist immediately.
- When disabled, preserve the existing lazy behavior and create the tables on the first result operation.
- Check for a missing database URL before attempting table creation.
- Respect configured result-table names and schemas.
- Document the new setting, including its default and the behavior of both values.
- Add focused tests for the new behavior.

Keep the implementation consistent with the existing database backend architecture and supported Python versions.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.