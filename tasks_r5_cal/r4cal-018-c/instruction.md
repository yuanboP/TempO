Add support for requesting multiple aggregations in one call across both synchronous and asyncio Redis TimeSeries range APIs:

- `range`
- `revrange`
- `mrange`
- `mrevrange`

For each API, `aggregation_type` must continue accepting a single string and must also accept a list of strings. When a list is provided, return each sample as `[timestamp, value_for_first_aggregation, value_for_second_aggregation, ...]`, preserving the requested aggregation order. Multi-range results must retain their existing labels and metadata structure while using that sample shape.

Keep existing single-aggregation behavior unchanged, including empty responses. If more than one aggregation is requested together with `GROUPBY`/`REDUCE`, raise `redis.exceptions.DataError` because that combination is unsupported.
