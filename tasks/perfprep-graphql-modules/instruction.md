Add support for an `extraSchemas` option on `GraphQLModule`. The option contains `GraphQLSchema` instances, including remote executable schemas, and those schemas must be combined with the module's own schema.

Schemas contributed through imported modules must remain available in the importing module. `GraphQLModule.mergeModules` must also preserve the extra schemas contributed by every merged module.

Add tests demonstrating that fields from a module's local schema and an extra schema can be queried together, while keeping all existing behavior working. Run the repository's build and test commands before finishing.
