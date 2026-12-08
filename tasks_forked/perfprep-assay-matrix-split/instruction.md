## Split a sample sheet by matrix

The bench keeps asking which vials ended up under which matrix key, and today the
only way to get that is to re-walk the rack by hand.

Add a method `split_by_matrix(self)` to `SampleSheet` in `assaylab/sheet.py`.

It returns a `dict` mapping every matrix key present in the sheet to the list of
`sample_id` values of the records carrying that key.

Behaviour:

- A matrix key appears in the result if and only if at least one record in the
  sheet carries it.
- Keys are ordered by where their matrix is first seen walking the records in
  rack order.
- Each list is in rack order.
- Records that land on the unclassified key are grouped under it like any other
  key; they are not dropped.
- An empty sheet returns an empty dict.

For example, on a sheet whose records resolve to `A, B, A`, the result is
`{"A": ["S0", "S2"], "B": ["S1"]}`.
