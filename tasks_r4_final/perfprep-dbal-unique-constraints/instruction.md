Add portable unique-constraint introspection to DBAL's schema metadata system.

Implement `MetadataProvider` support for ordered unique-constraint column metadata on DB2, MySQL, Oracle, PostgreSQL, SQL Server, and SQLite. Each platform metadata provider must expose `getUniqueConstraintColumnsForAllTables()` and `getUniqueConstraintColumnsForTable(?string $schemaName, string $tableName)`.

Add a `UniqueConstraintColumnMetadataRow` value object and integrate it into `IntrospectingSchemaProvider`. Extend `SchemaProvider` with `getUniqueConstraintsForTable(?string $schemaName, string $tableName): array`, and ensure `SchemaProvider::getAllTables()` includes each table's unique constraints with names, quoted identifiers, column ordering, and unnamed constraints preserved correctly.

Expose matching schema-manager entry points named `introspectTableUniqueConstraints()`, `introspectTableUniqueConstraintsByUnquotedName()`, and `introspectTableUniqueConstraintsByQuotedName()`. Existing schema introspection behavior must remain compatible.
