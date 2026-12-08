## Add `span_any` to `resonance/queries.py`

Callers building a timeline view need to pull the segments that match *any* of
a handful of tags and that are live during a window of interest. Today
`tagged_at` answers that for a single tag at a single instant, which is not
enough.

Add a function to `resonance/queries.py`:

```python
def span_any(archive, tags, start, end):
    ...
```

Behaviour:

- `tags` is any iterable of tag strings. A segment matches when it carries at
  least one of them. Duplicate tags in the iterable make no difference.
- A segment is in the window when its half-open range `[onset, offset)`
  overlaps the half-open window `[start, end)`. Touching at an endpoint is not
  an overlap: a segment ending exactly at `start`, or starting exactly at
  `end`, is excluded.
- The result is a list of `Segment` objects sorted by `(onset, seg_id)`.
- An empty `tags` iterable yields an empty list.
- Segments carrying none of the requested tags are never returned, and neither
  are untagged segments.
- Export `span_any` from `resonance/__init__.py` alongside the other queries.

The existing tests must keep passing.
