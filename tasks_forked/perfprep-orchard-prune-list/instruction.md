# Add a prune list to the harvest report

Field staff want the season report to tell them which trees to prune, instead of
reading the thinning list and the band tables side by side.

Extend `harvest_report` in `orchard/report.py` so each block entry gains a
`prune_list` key alongside the existing `bands` and `rows` keys.

`prune_list` is a list of dictionaries, one per tree in that block whose canopy
exposure is strictly below the block's `prune_threshold`:

```python
{"tree": "<tree id>", "exposure": <exposure value>, "row": <row index>}
```

Ordering: ascending by `exposure`, ties broken by ascending `tree` id.
A block with no tree under its threshold gets an empty list.

Everything already in the report keeps its current shape and values.
