## Suggestions for a set of fragments

`atlas.search` answers one prefix at a time. Add a companion that answers a
set of fragments and hands back a mapping.

```python
suggest_all(atlas, fragments, limit=5) -> dict[str, list[str]]
```

For each fragment in `fragments`, gather every row in the atlas whose `key`
starts with that fragment, order those rows by descending `population` and
then by ascending `key`, keep the leading `limit` of them, and use their
`name` values as the fragment's list.

Details:

- A fragment nothing starts with maps to an empty list.
- The empty fragment matches every row in the atlas.
- Repeated fragments collapse to one entry in the mapping; keys appear in
  the order the fragments were first seen.
- `limit` may be larger than the number of matches, in which case every
  match is listed.

Put `suggest_all` in `atlas/search.py`. Leave the existing functions and
tests alone.
