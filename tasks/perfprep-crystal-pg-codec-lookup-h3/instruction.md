Work in `/workspace/crystal`.

Add a typed schema-build helper named `build.getPgCodecByDatabaseName(serviceName, schemaName, typeName)` to `graphile-build-pg`.

The helper must return the PostgreSQL codec whose database identity matches the given service, schema, and PostgreSQL type name. Treat codecs whose PostgreSQL metadata has no explicit service name as belonging to the `main` service. If no matching codec exists, throw a clear error that identifies the requested database type.

Update the relevant TypeScript build interface so callers can use the helper with proper types. Keep the existing codec discovery behavior intact, and ensure the package builds successfully.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
