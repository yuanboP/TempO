## Annotate a sample series with the metadata of its wells

Add `annotate_samples(layout, samples)` to `platelab/series.py`.

It takes a `PlateLayout` and a list of `Sample` records and returns a list of
dictionaries, one per sample, in the same order the samples were given.

Each dictionary has exactly these keys:

- `code` -- the sample's well code
- `label` -- the plate label of that well, such as `"C07"`
- `reagent` -- the reagent loaded into that well
- `cycle` -- the sample's cycle
- `value` -- the sample's value

A sample whose code does not appear in the layout is left out of the result
entirely; it is not an error.

Nothing else in the package changes.
