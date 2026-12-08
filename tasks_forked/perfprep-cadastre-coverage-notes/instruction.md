## Coverage notes for one overlay

A reviewer reading the register can already ask `ZoningIndex` which parcels an
overlay takes in and which it leaves out. What they cannot get is the *wording*:
when a parcel is left out they have to work out for themselves which part of its
code disagreed with the overlay's mask expression.

Add `ZoningIndex.coverage_notes(rule_id, parcels)`.

It returns a list with one entry per parcel, in the order the parcels were
given. Each entry is a `CoverageNote`, a frozen dataclass exported from
`cadastre.overlays` with three fields:

* `code` -- the parcel's code
* `covered` -- `True` when the overlay takes the parcel in, `False` otherwise
* `note` -- one line, worded exactly the way the rest of the package words this
  outcome:

```
R4-118-07-N: covered
R4-118-07-E: suffix segment 'E' does not satisfy '{N,S}'
R9-118-07-N: sector segment 'R9' does not satisfy 'R4'
R4-118-07: suffix segment is missing, expected '{N,S}'
R4-118-07-N-2: unexpected suffix segment '2'
```

An empty roll gives an empty list. An unknown rule id raises `UnknownOverlay`,
as the other register queries do.
