## Manifest breakdown

Operations reconciles a customer's manifest against the card it was quoted on, and
they want the arithmetic laid out movement by movement rather than as one figure
per shipment.

Add `explain_manifest(card, shipments)` to `tariffkit/manifest.py`. It takes a
`RateCard` and an iterable of `Shipment` records and returns one breakdown per
movement, in the order the movements were given.

Each breakdown must expose:

- `reference` -- the movement's reference, unchanged
- `zone` -- the movement's zone, unchanged
- `billable_kg` -- the movement's billable weight, as an `int`
- `codes` -- the accessorial codes carried by that movement, as a tuple
- `base_cents` -- the ladder charge for that weight in that zone
- `surcharge_cents` -- the accessorial charge for that movement
- `total_cents` -- `base_cents + surcharge_cents`

Rules:

- Accessorial codes on a movement apply to that movement alone. Codes published
  as standing on the card itself are not charged to a movement that does not
  carry them, exactly as `quote_shipments` already treats them.
- A weight above the published ladder ceiling prices at the ceiling.
- An unpublished zone or an unknown accessorial code raises, as elsewhere.

Totals must agree with what `quote_shipments` returns for the same card and the
same movements.
