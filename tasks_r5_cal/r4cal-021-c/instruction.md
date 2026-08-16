Add two public C query-cursor APIs:

```c
bool ts_query_cursor_set_containing_byte_range(
  TSQueryCursor *cursor,
  uint32_t start_byte,
  uint32_t end_byte
);

bool ts_query_cursor_set_containing_point_range(
  TSQueryCursor *cursor,
  TSPoint start_point,
  TSPoint end_point
);
```

Each API restricts query results to matches whose nodes are fully contained in the given half-open byte or point range. A match that merely intersects the range must not be returned. The byte and point constraints are independent and must compose with each other and with the existing intersecting range APIs.

Follow the conventions of the existing range setters: return `false` for a reversed range without changing the cursor, treat an all-zero end as unbounded, retain the configured range across executions, and use a new cursor's full document as the default. The restriction must apply consistently when iterating either matches or captures.

Declare the APIs in the public header and implement them in the C library. Preserve all existing query behavior outside these new restrictions.
