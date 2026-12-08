You are a senior engineer PLANNING a change to this codebase. Do NOT write, edit, compile, or run any code.

First, explore the EXISTING codebase to understand its architecture, conventions, and any mechanisms already present. Then write a detailed implementation PLAN to a file named PLAN.md at the repository root.

Your PLAN.md must cover:
- Which files/modules you would change, and why
- The step-by-step approach to implement the feature
- Any risks, edge cases, or considerations a careful engineer should keep in mind before/while implementing

Feature to plan for:
---
Work in `/workspace/crystal`.

Add a typed schema-build helper named `build.getPgCodecByDatabaseName(serviceName, schemaName, typeName)` to `graphile-build-pg`.

The helper must return the PostgreSQL codec whose database identity matches the given service, schema, and PostgreSQL type name. Treat codecs whose PostgreSQL metadata has no explicit service name as belonging to the `main` service. If no matching codec exists, throw a clear error that identifies the requested database type.

Update the relevant TypeScript build interface so callers can use the helper with proper types. Keep the existing codec discovery behavior intact, and ensure the package builds successfully.

---
Output ONLY the PLAN.md file. Do NOT modify any source files.