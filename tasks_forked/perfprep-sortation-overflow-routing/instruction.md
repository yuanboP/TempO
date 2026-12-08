## Use the overflow table when no lane takes a parcel

Shift configurations already carry an `overflow` table, and `Plan` already reads
it into `plan.overflow` as an ordered list of `OverflowRule` objects, each with a
`pattern` and a `lane_id`.  `Router.dispatch` ignores it today: a parcel that no
lane is set up for is counted as rejected and `None` comes back.

Teach `Router.dispatch` to consult the table.

Behaviour:

* A lane that is set up for the parcel and still has room is used as it is now.
  The overflow table is only consulted once every lane has been ruled out.
* Overflow rules are considered in the order they appear in `plan.overflow`.  For
  the first rule whose `pattern` matches the parcel code, the parcel is booked
  onto that rule's `lane_id` and the lane id is returned.
* A rule whose lane is out of service, or whose lane is already at capacity, does
  not stop the walk: the remaining rules are still considered.  A parcel may
  therefore be booked onto a lane through the overflow table even when that
  lane's own pattern does not name the parcel.
* If no rule places the parcel, `dispatch` returns `None` and increments
  `router.rejected`, exactly as it does today.  `router.rejected` must not be
  incremented for a parcel that the overflow table placed.
* `Router.counts` / `Router.tally()` keep counting every parcel booked onto a
  lane, whichever route it took.

The existing tests must keep passing.
