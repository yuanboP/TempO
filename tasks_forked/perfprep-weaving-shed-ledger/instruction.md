## Add a shed ledger to `loomworks.report`

Weavers checking a draft against a photograph want to read the cloth pick by
pick rather than end by end. The reports we have describe columns of the
drawdown; this one describes rows.

Add `shed_ledger(draft)` to `loomworks/report.py`. It returns a list with one
entry per pick, in treadling order. Each entry is a dict with exactly these
keys:

* `"pick"` -- the 0-based index of the pick
* `"treadle"` -- the treadle number pressed on that pick
* `"raised"` -- a tuple of the 0-based warp end indices standing raised on that
  pick, in ascending order
* `"balance"` -- the number of raised ends minus the number of lowered ends

For a four-end plain weave woven for two picks:

```python
>>> from loomworks import patterns, report
>>> report.shed_ledger(patterns.plain_weave(ends=4, picks=2))
[{'pick': 0, 'treadle': 0, 'raised': (0, 2), 'balance': 0},
 {'pick': 1, 'treadle': 1, 'raised': (1, 3), 'balance': 0}]
```

The existing reports and tests must keep working unchanged.
