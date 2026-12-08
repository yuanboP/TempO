## Add a shade drift report

The floor supervisors sign off a lot by comparing every card against the lot's
target shade. Today they read `strength_table` and do the subtraction by hand on
the printout, which is where the transcription mistakes come from.

Add `drift_report(lot)` to `dyehouse/reports.py`.

It returns a list with one row per recipe, in card order. Each row is a tuple:

```
(code, shade, delta)
```

* `code` is the recipe's code.
* `shade` is the recipe's shade reading in the lot's vat capacity, rounded to
  6 decimal places -- the same number `strength_table` reports.
* `delta` is `shade - lot.target`, rounded to 6 decimal places.

Example, for a lot with `target = 1.25`:

```
>>> drift_report(lot)[:2]
[('W000', 1.105529, -0.144471), ('W001', 0.903854, -0.346146)]
```

Rows are never dropped or reordered, even when the delta is zero.
