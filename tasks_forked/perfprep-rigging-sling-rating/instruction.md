## Slings must be rated for the whole leg

`riggingplan.plan` walks a rig and records, for every point, the sling that
carries that point from the point above it. Today `select_sling` sizes that
sling from the point's own dead weight -- a pick's mass, or a spreader bar's
tare. For bars that is simply wrong: the sling above a bar carries the bar
*and* every leg hanging off it, so a planned bar can come back wearing a sling
rated far below what it actually holds.

Change planning so the sling recorded for a point is the smallest sling in
stock whose working load limit covers the design-factored **suspended load** at
that point -- its own dead weight plus the whole rig below it. Picks are
unaffected; nothing hangs below them.

Worked example: bar `B1`, tare 40 kg, carrying two 300 kg picks, currently
comes back with `SL-050`. It should come back with the sling rated for
640 x 1.25 = 800 kg, i.e. `SL-100` out of `yard_stock()`.

`sling_for_leg` already answers this question for a leg quoted on its own, and
a planned rig must now agree with it at every point.

Please keep everything else as it is: `select_sling(node, catalog)` stays
callable with those two arguments, entry `load_kg`, walk order, depths and
flags are unchanged, and the existing tests must still pass untouched.
