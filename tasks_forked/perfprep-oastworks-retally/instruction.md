# Bind a cooling tray to a redrafted pocket list

After hops have been turned out onto a cooling tray, a brewery may send
a new pocket list. Add a module `oastworks/retally.py` that exposes:

* `Retally` — a result type with attributes `bound`, `fresh`, and `released`
* `retally_tray(tray, tickets)` — bind pokes already on `tray` to the
  given `PocketTicket` values

Behaviour:

1. Consider tickets in list order. For each ticket, bind it to a poke
   on the tray whose tally equals `ticket.tally` and that has not already
   been bound by an earlier ticket. If no such poke is on the tray, the
   ticket is fresh.
2. A poke binds to at most one ticket.
3. Every poke on the tray that was not bound is released.
4. `bound` is a list of `(poke, ticket)` pairs in ticket order.
5. `fresh` is the unmatched tickets in ticket order.
6. `released` is the unbound pokes in the tray's original order.
7. Leave `tray.pokes` unchanged. Tallies on one tray are distinct.

Do not rewrite the rest of the package. The existing tests must still pass.
