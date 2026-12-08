## Add a per-specimen stratum column

`crucible.report` can tally a docket by stratum, but there is no way to line a
docket's strata up next to the specimens themselves. Bench operators paste a
docket into a spreadsheet and want the stratum label sitting in a column beside
each row.

Add to `crucible/report.py`:

```python
def stratum_column(batch, spec):
    ...
```

It returns a tuple of stratum labels, one per specimen, in the batch's own
order — so `stratum_column(batch, spec)[i]` is the label of `batch[i]`.

Behaviour:

- labels are rendered exactly the way `stratum_tally` and `heaviest_tags`
  render them, so a label produced here compares equal to the matching label
  from those reports;
- specimens that fall in the same stratum get the identical label string;
- an empty docket gives `()`;
- a single-axis spec and a four-axis spec both work;
- specimens hitting the fallback branches of an axis (an alloy code that is not
  in the family table, an unlogged shift) are labelled like any other.

Do not change the public behaviour of anything already in the package.
