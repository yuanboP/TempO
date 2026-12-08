# Cutting tickets

The loft floor issues a cutting ticket for every panel so the cutter
can mark cloth from a handheld slip instead of the lofting table.

Add `clewloft.yard.cutting_tickets(suit)` returning a list of dicts,
one per panel, in suit order. Each dict is the same document
`preview_panel(suit, index)` already returns for that panel:

- `name`
- `luff_mm`, `leech_mm`, `foot_mm` — lofted edges (integers)
- `cloth_run_mm` — cloth that panel consumes along the bolt
- `weight_g` — that panel's cloth weight
- `cloth` — the suit cloth id

A panel's lofted edges already include the suit seam on joining
edges and the suit tabling on free edges. Tickets must agree with
`cut_suit` on those edges, and the per-panel `cloth_run_mm` and
`weight_g` values must sum to `cloth_bill`.

An empty suit yields an empty list.
