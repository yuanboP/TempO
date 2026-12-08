Implement `compose` in `maltings/shipment.py`.

`compose(booth, brief)` returns a `Shipment` that fills `brief` from lots
on the booth.

`brief` is a `Brief` with fields `buyer`, `grade`, `moisture_lo`,
`moisture_hi`, `quarters`, and `season`. When `season` is `None`, every
season is eligible.

A lot may be taken only when all of these hold:

- `held` is false
- `grade` equals `brief.grade`
- `moisture` lies in the closed interval [`moisture_lo`, `moisture_hi`]
- `season` equals `brief.season` whenever `brief.season` is not `None`

Take quarters from matching lots in ascending `kiln_pass`, breaking ties
by `mark` (lexicographic). From each lot take `min(lot.quarters, remaining)`
and append a `Sack(mark, quarters, grade)`. Stop when the brief's
`quarters` are fully taken.

Return `Shipment(buyer, sacks)` whose sack quarters sum to `brief.quarters`.
If matching lots cannot fill the brief, raise `FloorError`.

Do not change how steep, couch, kiln, hold, or binning work. Existing
floor tests must keep passing.
