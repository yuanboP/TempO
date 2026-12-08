## Load notes for a whole kiln load

`kilnhouse.report` can describe one glaze at a time. A studio loading a kiln wants the
same note for every piece going in, in one call.

Add to `kilnhouse/report.py`:

```python
def load_summary(root, pieces):
    ...
```

`root` is a studio folder. `pieces` is a list of `kilnhouse.pieces.Piece`.

Return a list of strings, one per piece, in the order the pieces were given.

- When the piece's `glaze_code` is listed in the studio's profile book, the line is
  `"{tag}: cone {peak_cone}, hold {hold_minutes}m, {atmosphere}"` -- for example
  `"bowl-1: cone 10, hold 20m, reduction"`. Note the line is keyed on the piece's tag,
  not on the glaze code, which is what `describe_glaze` uses.
- When the code is not listed, the line is `"{tag}: unknown glaze {code}"` -- for
  example `"vase-1: unknown glaze not-a-glaze"`.

Aliases resolve exactly as they do everywhere else in the package, and the same piece
tag may repeat inside a single load.

Leave `describe_glaze` and `describe_ramp` as they are.
