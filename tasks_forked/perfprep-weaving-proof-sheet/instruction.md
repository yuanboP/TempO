# Proof sheet for a whole drawdown

`loomworks.proofing` renders single picks today: `pick_line` draws one pick as
point-paper marks, `shed_note` names the shafts it raises. Weavers want the
same picture for the entire cloth before they dress the loom.

Add to `loomworks/proofing.py`:

```python
proof_sheet(draft, repeats=1)
```

It returns a list of strings, one string per pick of the drawdown, in weaving
order, first pick first. The list holds `repeats * draft.picks()` strings, so
`repeats=3` on a 32-pick treadling gives 96 lines.

Each line is three fields joined by `|`:

1. the row number within the whole sheet, starting at 1, right-aligned in a
   four-character field (`"%4d"`);
2. one character per warp end, in threading order: `WARP_MARK` where that end
   lies on the face of the cloth for that pick, `WEFT_MARK` where it does not;
3. the treadle letter for that pick, as `treadle_letter` gives it.

For a plain-weave draft threaded `0, 1, 0, 1` with treadling `0, 1`,
`proof_sheet(draft, 2)` is:

```
   1|#.#.|a
   2|.#.#|b
   3|#.#.|a
   4|.#.#|b
```

The treadling repeats, so row 3 above draws the same pick as row 1. Leave the
existing functions in the module as they are.
