## Collision report at the intake desk

The intake desk in `pigment/intake.py` handles the trays the mixing bench sends
up against the shade book. Right now it can say *which* incoming codes the book
already holds, but the bench keeps asking the follow-up question by hand: which
book entry is the incoming swatch colliding with?

Add `collision_report(book, batch)` to `pigment/intake.py`.

Behaviour:

- `book` and `batch` are sequences of `Swatch`. Codes are unique within each.
- Return a list of `(batch_code, book_code)` pairs.
- Emit one pair for every batch swatch the bench reads as the same shade as some
  book entry.
- When several book entries carry that shade, pair with the one that appears
  earliest in `book`.
- Batch swatches that collide with nothing are left out entirely.
- The returned list follows `batch` order.
- An empty `book` or an empty `batch` yields `[]`.

Example:

```python
book = [make_swatch("K1", "ochre", BASE, gloss=22),
        make_swatch("K2", "ochre twin", scaled(BASE, 2.0), gloss=26),
        make_swatch("K3", "slate", OTHER, gloss=48)]
batch = [make_swatch("N1", "gorse", GORSE, gloss=5),
         make_swatch("N2", "ochre dim", scaled(BASE, 0.5), gloss=20)]

collision_report(book, batch) == [("N2", "K1")]
```
