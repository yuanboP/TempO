## Crowding report

Beekeepers walking a yard want to know, hive by hive, who else in the same yard
is running the same maternal line.

Add `crowding_report(yard, client)` to `apiary/lineage.py`. `yard` is an
`apiary.yard.Yard` and `client` is an `apiary.registry.RegistryClient`.

It returns one entry per hive, ordered by hive tag ascending:

```python
{"tag": "WF-03", "line": "bruckmoor-tor", "shares_with": ["WF-09", "WF-15"]}
```

Rules:

* `line` is the canonical form (`normalise_line`) of the maternal line on the
  queen's registry record, or `None` when the registry holds no record for that
  hive's queen code.
* `shares_with` holds the tags of the *other* hives in the same yard whose queen
  carries the same canonical line, sorted ascending. A hive never lists itself.
* A hive whose `line` is `None` has an empty `shares_with`, and never appears in
  another hive's `shares_with`.
* Two hives may carry the same queen code; they then share a line with each
  other like any other pair.
* An empty yard gives `[]`.

The existing tests must keep passing.
