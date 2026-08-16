Add support for per-execution ClickHouse settings in the SQLAlchemy dialect.

A SQLAlchemy statement or connection may provide a `settings` mapping through `execution_options`. Those settings must apply to that execution, including executions that use multiple parameter sets, and must not leak into later executions that do not specify them.

Keep the existing behavior unchanged when no `settings` execution option is present. Implement the feature in the repository and ensure the existing test suite remains compatible.
