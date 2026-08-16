Dask DataFrames and Series with known divisions should support reverse label slicing with `.loc[::-1]`, matching pandas row order and values.

Implement this behavior so it remains lazy and composes correctly with ordinary column selection, including both `frame.loc[::-1][[...]]` and `frame.loc[::-1, [...]]`. Existing forward `.loc` slicing behavior must continue to work.
