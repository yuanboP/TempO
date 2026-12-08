## Add `run_swatch_card` to `dyehouse/runs.py`

Studios send us a **swatch card**: a short written list of the pieces they
want dipped, in the order they want to see them pinned to the card.  Today
the sample room types the card into a lot by hand.  We want one call that
takes the card and gives back the finished card.

Add to `dyehouse/runs.py`:

```python
def run_swatch_card(swatches, liquor_ratio=DEFAULT_LIQUOR_RATIO):
    ...
```

Behaviour:

* `swatches` is any iterable of `Swatch` (the sample room hands us a
  generator as often as a list, so read it through once).
* Every swatch on the card is dipped at `liquor_ratio`, and the result is
  the same `Dyed` record the rest of the module produces for that swatch at
  that ratio.
* Return a `RunReport` built with `dyehouse.report.collate`, so `entries`
  is in card order and `recipes` is the sorted set of recipe names that
  appear on the card.
* An empty card gives back an empty report rather than raising.

A card normally repeats a small number of recipes down its length -- three
or four recipes shown at a run of different depths of shade -- so the same
recipe name will show up on many rows.
