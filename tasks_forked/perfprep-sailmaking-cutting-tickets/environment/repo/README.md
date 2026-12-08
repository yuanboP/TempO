# clewloft

Loft a sail *suit* onto bolt cloth and issue the yard cuts.

A `Suit` is cloth plus an ordered list of `Panel`s. `loft(suit)` binds
that suit to a `Lofting` — lofted edge lengths (allowances and camber
already applied) and the cloth bill. `cut_suit`, `cloth_bill` and
`preview_panel` are the yard-floor operations built on top.

```python
from clewloft.patterns import working_jib
from clewloft.yard import cut_suit, cloth_bill, preview_panel

suit = working_jib()
for cut in cut_suit(suit):
    print(cut.name, cut.luff_mm, cut.leech_mm, cut.foot_mm)
print(cloth_bill(suit))
print(preview_panel(suit, 0))
```

Panels name their joining edges (`luff` / `leech` / `foot`). Joins take
the suit's seam allowance; free edges take the tabling. Luff is lofted
with a shallow draft, leech with a fuller roach.

`python3 -m unittest discover -s tests`
