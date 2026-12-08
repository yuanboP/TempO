Add an opt-in `SerializeNull` boolean property to `QueryAttribute`.

When `SerializeNull = true` is applied to a nullable property:

- object properties flattened into a request query string must be emitted as `key=` when their value is `null`;
- properties of a strongly typed `[Body(BodySerializationMethod.UrlEncoded)]` body must be emitted as `key=` when their value is `null`.

Properties that do not opt in must continue to be omitted when null. Preserve existing aliases, query prefixes/delimiters, formatting, collection handling, dictionaries, and non-null behavior.


---

**Engineering discipline.** Before implementing, write down in a comment or scratch note: (1) the realistic workload scale this feature must handle (sizes, counts, frequencies); (2) a cost budget: how many times should the expensive operations involved (callbacks, scans, renders, queries, allocations) run at that scale. Implement the feature, then walk through your hot path once against that budget before declaring the work done.
