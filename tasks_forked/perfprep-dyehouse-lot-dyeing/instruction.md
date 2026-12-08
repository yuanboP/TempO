## Dye a whole lot to one recipe

`dyehouse.runs` can sample a lot, rinse a lot and strip a lot, but the one job
the studio actually books most often — putting a whole lot of skeins through a
recipe — still has to be done a skein at a time by the caller.

Add `dye_lot` to `dyehouse/runs.py`:

```python
dye_lot(skeins, recipe, litres=vats.DEFAULT_LITRES, on_fault="raise")
```

Behaviour:

- Returns a list of `Dyed` records, one per skein, in the order the skeins were
  handed in.
- Each record must be what `dye_skein(skein, recipe, litres)` gives back for
  that skein — same id, same shade, same depth, same uptake.
- `recipe` takes the same forms as everywhere else in the package: a `Recipe`, a
  `"shade/depth/mordant"` slip, or a mapping out of the order book.
- `litres` sets the strength of the bath the lot goes through, the same way it
  does for `sample_lot` and `dye_skein`.
- `on_fault="raise"` (the default) lets a `FibreFault` come back out to the
  caller.
- `on_fault="skip"` puts `None` in that skein's slot and carries on through the
  rest of the lot.
- Any other `on_fault` value raises `ValueError` before a single skein is wetted.
- An empty lot gives back `[]`.

Export `dye_lot` from the package alongside the other lot jobs.
