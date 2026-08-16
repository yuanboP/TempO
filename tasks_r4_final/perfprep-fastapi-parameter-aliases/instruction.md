Update FastAPI's Pydantic v2 parameter handling so that `validation_alias` and `serialization_alias` are honored consistently by parameter declarations.

For query, header, cookie, path, and body parameters:

- Request extraction must accept a non-empty string `validation_alias`, falling back to the existing alias/name behavior when it is absent.
- Validation error locations must report the accepted validation name.
- OpenAPI parameter names and generated schema titles must use the alias appropriate to validation or serialization mode.
- Existing `alias=` behavior must remain backward compatible, including when no explicit validation or serialization alias is provided.

Implement the change in the existing FastAPI codebase and keep the public API unchanged.
