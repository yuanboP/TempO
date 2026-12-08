Work in `/workspace/crystal`.

Add a typed schema-build helper named `build.getPgCodecByDatabaseName(serviceName, schemaName, typeName)` to `graphile-build-pg`.

The helper must return the PostgreSQL codec whose database identity matches the given service, schema, and PostgreSQL type name. Treat codecs whose PostgreSQL metadata has no explicit service name as belonging to the `main` service. If no matching codec exists, throw a clear error that identifies the requested database type.

Update the relevant TypeScript build interface so callers can use the helper with proper types. Keep the existing codec discovery behavior intact, and ensure the package builds successfully.


---

**Performance note.** This is a mature, performance-sensitive codebase. Where the codebase already provides an efficient mechanism for what you need (for example: an existing cache, index or lookup map, batch/bulk path, dedup set, dirty-flag, or precomputed structure), reuse it rather than re-implementing equivalent logic from scratch. Your solution must remain functionally correct and must not introduce performance regressions relative to the surrounding code.
