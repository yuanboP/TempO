Add an opt-in `SerializeNull` boolean property to `QueryAttribute`.

When `SerializeNull = true` is applied to a nullable property:

- object properties flattened into a request query string must be emitted as `key=` when their value is `null`;
- properties of a strongly typed `[Body(BodySerializationMethod.UrlEncoded)]` body must be emitted as `key=` when their value is `null`.

Properties that do not opt in must continue to be omitted when null. Preserve existing aliases, query prefixes/delimiters, formatting, collection handling, dictionaries, and non-null behavior.
