# Per-field GraphQL filter handlers

Add configurable handlers for individual fields in generated GraphQL filters.

Expose a `filter_handlers` keyword option inside a resource's `graphql do` block. Each entry maps a field name to an MFA tuple:

```elixir
filter_handlers(
  id: {AshGraphql.Resource.RelayIdFilter, :handle, []},
  code: {MyApp.FilterHandlers, :normalize_code, []}
)
```

For every operator supplied for a configured field, invoke the MFA as:

```elixir
apply(module, function, [resource, operator, operand | extra_args])
```

Use the returned value as that operator's filter operand. Existing filtering behavior for fields without a handler must remain unchanged.

Also provide `AshGraphql.Resource.RelayIdFilter.handle/3`. It must accept Relay global IDs belonging to the configured resource and translate scalar operands and list operands such as `in` into that resource's primary-key values. Values that are not valid Relay IDs for the resource must be left unchanged.
