# Add support for extra schemas

Extend `GraphQLModule` with an `extraSchemas` option that accepts an array of executable `GraphQLSchema` objects or an option factory returning that array.

Extra schemas must be combined with the module's local schema, inherited through imported modules, and preserved by `GraphQLModule.mergeModules`. Queries must be able to resolve fields from both local and extra schemas.
