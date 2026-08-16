Extend the public `experimental_streamedQuery` helper in `@tanstack/query-core` so callers can accumulate streamed chunks into an arbitrary result type.

Add these options:

- `reducer(accumulator, chunk)`, which returns the next accumulated value.
- `initialValue`, which supplies the accumulator's initial value and is required whenever a custom reducer is provided.

Without a custom reducer, the helper must retain its current default behavior of returning an array of streamed chunks. Custom accumulation must work with the existing `reset`, `append`, and `replace` refetch modes, and the TypeScript API should infer the chunk and accumulated result types while rejecting a custom reducer that omits `initialValue`.
