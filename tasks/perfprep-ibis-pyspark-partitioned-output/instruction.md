Add partitioned output support to the PySpark backend.

- Extend `Backend.create_table` with a `partition_by` keyword argument that accepts either one column name or a list of column names. When an expression is supplied, create the Spark table partitioned by those columns.
- Add PySpark support for passing the Spark writer option `partitionBy` to `Table.to_parquet`, so partitioned Parquet datasets use Hive-style `column=value` directories and can be read back with Spark/Ibis.
- Preserve existing unpartitioned `create_table` and `to_parquet` behavior.
- Add coverage for one-column and two-column table partitions and partitioned Parquet round trips.
