Work in `/workspace/crystal`.

Add a typed schema-build helper named `build.getPgCodecByDatabaseName(serviceName, schemaName, typeName)` to `graphile-build-pg`.

The helper must return the PostgreSQL codec whose database identity matches the given service, schema, and PostgreSQL type name. Treat codecs whose PostgreSQL metadata has no explicit service name as belonging to the `main` service. If no matching codec exists, throw a clear error that identifies the requested database type.

Update the relevant TypeScript build interface so callers can use the helper with proper types. Keep the existing codec discovery behavior intact, and ensure the package builds successfully.


---

**Note.** Write production-quality, efficient code.
