Add `LockDesk.relodge_packet(holds)` so a keeper can issue relodge tickets for a packet of holds after a turn-away.

A hold names a craft and the cargo units the owner will leave ashore. The reduced draft is the craft's draft minus the sum of those units' `draught_relief`, not below zero. Beam and pound stay as on the craft.

Each item of the result is a `RelodgeTicket` with `hold_id`, `craft_id`, and the same clearance fields as `PassageScore` (`pound_id`, `draft`, `beam`, `sill_water`, `chamber_beam`, `clears`, `headroom`, `sill_margin`) for the reduced craft. A reduced craft clears when its draft is strictly below the desk's sill water for that pound and its beam is at most the chamber beam. `headroom` and `sill_margin` are both sill water minus reduced draft.

Raise `UnknownCraft` when a hold names a craft the desk has not turned away. Raise `EmptyHold` when a hold lists no cargo units. Return tickets in hold order.

The tickets must follow the circular currently loaded on the desk.
