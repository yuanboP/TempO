## Conservation slips

The conservation studio wants the damaged leaves of a volume pulled out onto a
slip so a binder can find them at the bench without reading the whole volume.

Add `conservation_slip(press, volume)` to `bindery/reports.py`.

It returns a **list of dicts**, one entry per gathering that contains at least
one leaf whose condition is not `"sound"`, in sewing order. Gatherings whose
leaves are all sound are left out entirely. Each entry is:

```python
{
    "signature": <the gathering signature>,
    "flagged": [
        {"leaf": <leaf id>, "folio": <folio number>, "condition": <condition>},
        ...
    ],
}
```

`flagged` is ordered by ascending folio number. `folio` is the folio number the
leaf sits on within the volume, the same number the rest of the paperwork
reports.

If the volume has no damaged leaves at all, return an empty list.

Example, for a volume `MS 4` sewn as `A(a1 sound, a2 foxed, a3 sound)`,
`B(b1 sound, b2 sound)`, `C(c1 torn)`:

```python
[
    {"signature": "A", "flagged": [{"leaf": "a2", "folio": 2, "condition": "foxed"}]},
    {"signature": "C", "flagged": [{"leaf": "c1", "folio": 6, "condition": "torn"}]},
]
```

The existing tests must keep passing.
