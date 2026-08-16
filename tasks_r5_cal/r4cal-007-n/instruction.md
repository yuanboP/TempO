Add packed binary JSON representation support for primitive `float[]` and
`double[]` vectors.

When `JsonFormat.Shape.BINARY` is selected for either array type, serialize the
vector as one binary value. For textual JSON generators this is a Base64 JSON
string containing the IEEE-754 bit patterns in network byte order: four bytes
per `float` and eight bytes per `double`.

The shape must be selectable both with `@JsonFormat(shape = BINARY)` on a
property and with a per-type `ObjectMapper` format override. A property-level
`NATURAL` or `ARRAY` shape must continue to force the normal numeric JSON array.
Existing default array serialization must remain unchanged.

Deserialization of `float[]` and `double[]` must accept the packed binary form
in addition to the existing numeric-array form. Reject packed byte lengths that
are not multiples of four for `float[]` or eight for `double[]`. Preserve the
existing handling of embedded binary values and numeric-array inputs.
