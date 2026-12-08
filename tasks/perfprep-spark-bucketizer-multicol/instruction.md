Work in `/workspace/spark`.

Extend Spark ML's `Bucketizer` to support bucketizing multiple columns in one transformer while keeping the existing single-column API fully compatible.

Add the public multi-column parameters and methods following Spark ML conventions:

- `inputCols` with `setInputCols(Array[String])` and `getInputCols`
- `outputCols` with `setOutputCols(Array[String])` and `getOutputCols`
- `splitsArray` with `setSplitsArray(Array[Array[Double]])` and `getSplitsArray`

For multi-column use, each input column must use the split-point array at the same index and write to the output column at that index. Validate that all three arrays are set together, are non-empty where appropriate, have matching lengths, contain valid split arrays, use numeric input columns, and do not create ambiguous duplicate outputs.

Apply `handleInvalid = error`, `skip`, and `keep` consistently across all selected input columns. Preserve or replace unrelated/existing columns as Spark's `withColumn` behavior does, and attach correct nominal bucket metadata to every output column. Keep the original `inputCol`, `outputCol`, and `splits` behavior unchanged.

The new parameters must survive `copy`, save/load persistence, and Java use. Add focused Scala and Java tests plus updated Scala and Java examples demonstrating the multi-column API.

Use the repository's existing style and test conventions. Do not run Spark tests as root.
