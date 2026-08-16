Update the Databricks backend so read-only users can create an Ibis connection and query existing data even when they do not have permission to create a Databricks volume. Users who do have the required privileges must still be able to execute Ibis in-memory tables normally, including repeated in-memory-table executions on the same connection.

Work in `/app/ibis`. Keep the change scoped to the Databricks backend and preserve the existing public API, including `ibis.databricks.from_connection(...)` and the `memtable_volume` option.
