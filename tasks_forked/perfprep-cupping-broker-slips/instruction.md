Add `issue_broker_slips(room, lots)` to `tea_room/slips.py`.

The function takes a `TastingRoom` and a sequence of `LeafLot` values
and returns a list of `BrokerSlip`, one per lot, in the same order.

Each slip reports:

- `lot_id`, `garden`, `grade`, and `flush` taken from the lot
- `liquor`, `infusion`, and `leaf` as reported by `score_liquor`,
  `score_infusion`, and `score_leaf` for that room and lot

An empty sequence yields an empty list.

If a lot cannot be seated on the room's tray, raise the same error
`seat_lot` raises.

Leave the scoring rules and the existing helpers unchanged.
