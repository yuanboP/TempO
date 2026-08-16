Extend `ByteBuffer` with indexed tuple-integer operations for tuple arities 2 through 15.

Add overloads with these shapes for every supported arity:

- `getMultipleIntegers(at:endianness:as:)` returns an optional tuple of `FixedWidthInteger` values.
- `setMultipleIntegers(_:...:at:endianness:as:)` returns the number of bytes written.

Match the established `getInteger` and `setInteger` semantics:

- Values occupy consecutive bytes in tuple order.
- Both big- and little-endian operation must work for mixed integer widths.
- A get succeeds only when the complete requested byte range is readable; otherwise it returns `nil`, including when the starting index precedes `readerIndex`.
- A get does not move either index.
- A set may grow storage as needed, does not move either index, and reports the total byte count.
- Existing `readMultipleIntegers`, `peekMultipleIntegers`, and `writeMultipleIntegers` behavior must remain compatible.

Implement the feature in the existing Swift package and keep the public API style consistent with the neighboring `ByteBuffer` integer APIs.
