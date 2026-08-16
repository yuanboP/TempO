Add public field-operation helpers for array partial upserts.

Expose `FieldOp` and `FieldOpType` from the top-level `pymilvus` package. `FieldOp` must provide `replace()`, `array_append()`, and `array_remove()` helpers. Extend synchronous and asynchronous upsert APIs so callers can pass a `field_ops` mapping keyed by field name. Mapping values must accept helper results, `FieldOpType` values, their integer values, and case-insensitive string names `replace`, `array_append`, and `array_remove`.

For array append, the supplied array values are appended to the stored array. For array remove, every stored element equal to any supplied value is removed. Replace remains the default behavior. A non-replace field operation must automatically enable partial-update semantics, so callers do not also need to pass `partial_update=True`. Existing upserts without `field_ops` must remain unchanged. Invalid operation values must raise the package's normal parameter error.
