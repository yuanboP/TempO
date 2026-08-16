Add context-aware variants of the default and environment resource helpers in the `go.opentelemetry.io/otel/sdk/resource` package.

Implement these public functions:

- `DefaultWithContext(ctx context.Context) *Resource`, which builds the default resource using the supplied context.
- `EnvironmentWithContext(ctx context.Context) *Resource`, which reads the environment resource using the supplied context.

Keep the existing `Default()` and `Environment()` functions working and have them use `context.Background()` through the new variants. Preserve the existing resource attributes, error handling, and package behavior. Add focused unit tests for the new APIs.
