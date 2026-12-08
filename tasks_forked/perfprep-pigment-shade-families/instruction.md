## Group a run of swatches into shade families

The sample book prints one row per swatch, but the bench also wants the run
collapsed into the families it actually contains, so a mixer can see at a glance
which codes are interchangeable under a given light.

Add to `palette/families.py`:

```python
def shade_families(swatches, illuminant):
    ...
```

Behaviour:

- Every swatch belongs to exactly one family, decided by `shade_key` applied to
  that swatch's reading under `illuminant`.
- The return value is a list of `(label, codes)` pairs, where `label` is
  `family_label` of the family's key and `codes` is the list of bench codes in
  that family, sorted ascending.
- The pairs are ordered by `label` ascending.
- An empty run gives an empty list.
- A family label that no swatch falls into does not appear.

For a run of `S0001` and `S0002` that share a key and `S0003` that does not, the
result looks like `[("V1-B4-chromatic", ["S0003"]), ("V2-B6-chromatic",
["S0001", "S0002"])]`.
