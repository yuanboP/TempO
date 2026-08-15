Add a statistics selector.

`csvscan.stats` already reports individual statistics about a source. Add a function

    profile(source, column, wanted)

where `wanted` is a list of statistic names drawn from

    "rows", "sum", "max", "min", "distinct"

It returns a dict with exactly the requested names as keys, each mapped to that
statistic of the given column, and must accept them in any order and any subset.

Each value must equal what the existing statistic for that name returns for the same
source and column. An empty `wanted` returns an empty dict. A name that is not one of
the five raises `ValueError`. A source with no rows gives zero rows, a sum of zero,
`None` for both max and min, and zero distinct values.

Keep the existing functions unchanged and the existing test suite passing.
