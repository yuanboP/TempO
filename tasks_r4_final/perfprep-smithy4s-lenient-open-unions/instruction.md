Update Smithy4s JSON decoding so that `Json.jsoniter.withLenientTaggedUnionDecoding` supports open unions (unions with an `@jsonUnknown` alternative).

When lenient tagged-union decoding is enabled:

- Ignore union object fields whose value is JSON `null`.
- Decode exactly one non-null known field as its declared union alternative.
- Decode exactly one non-null unrecognized field through the `@jsonUnknown` alternative, preserving the unrecognized tag and its value as the tagged JSON object expected by an open union.
- Reject empty/all-null objects and objects containing more than one non-null field.

Keep ordinary (non-lenient) tagged-union behavior unchanged. Implement the change in the existing JSON codec compiler and keep the project tests passing.
