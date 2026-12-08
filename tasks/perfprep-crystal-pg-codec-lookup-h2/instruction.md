Work in `/workspace/crystal`.

Add a typed schema-build helper named `build.getPgCodecByDatabaseName(serviceName, schemaName, typeName)` to `graphile-build-pg`.

The helper must return the PostgreSQL codec whose database identity matches the given service, schema, and PostgreSQL type name. Treat codecs whose PostgreSQL metadata has no explicit service name as belonging to the `main` service. If no matching codec exists, throw a clear error that identifies the requested database type.

Update the relevant TypeScript build interface so callers can use the helper with proper types. Keep the existing codec discovery behavior intact, and ensure the package builds successfully.


---

**Process note.** Before implementing each function or method, first examine how the existing codebase implements analogous operations, and preserve its patterns — including any efficiency mechanisms it uses. After writing, re-examine specifically the functions you wrote from scratch (rather than by extending an existing helper): these deserve a second look before you finish.
