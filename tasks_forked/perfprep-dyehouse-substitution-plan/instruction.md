## Add a substitution plan

When a run comes in, a dyer has to pull a shortlist for each lot one at a time
and then copy the results onto the run sheet by hand. Give them the run sheet
directly.

Add `substitution_plan` to `dyehouse/api.py`:

```python
substitution_plan(book, lots, limit=3) -> dict
```

`book` is a `RecipeBook` and `lots` is an iterable of `Lot`. Return a dict with
exactly two keys.

`"entries"` is a list with one dict per lot, in the order the lots were given.
Each entry has exactly these keys:

- `"lot"` — the lot's code
- `"primary"` — the recipe code of the nearest candidate for that lot
- `"strength"` — that candidate's strength, rounded to 4 decimal places
- `"delta"` — that candidate's delta, rounded to 4 decimal places
- `"alternates"` — the recipe codes of the candidates ranked after the primary,
  in rank order, keeping only those whose delta falls inside the tolerance band
  for the lot's substrate, and no more than `limit` of them

`"unmatched"` is a list of the codes of the lots that had no candidate at all,
in the order those lots were given.

Ranking, deltas and tolerance bands already mean something in this package, and
`substitution_plan` has to agree with them. A lot on cloth the book cannot be
projected onto has no candidates at all: its entry carries `None` for
`"primary"`, `"strength"` and `"delta"`, an empty list for `"alternates"`, and
its code shows up in `"unmatched"`.

An empty run gives back `{"entries": [], "unmatched": []}`.
