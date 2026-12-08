# Dock tickets for a bargain

Every slab that leaves the wharf needs a dock ticket the mate can
check against the bargain. Add `issue_dock_tickets(bargain)` in
`slateyard/tickets.py`.

The function returns a list of `Ticket` objects, one per slab on the
bargain, in the same order as `bargain.slabs`. A bargain with no slabs
returns an empty list.

Each ticket carries:

- `tally_mark`, `vein`, `length_in`, `width_in`, and `thickness_in`
  copied from the slab
- `bargain_stamp` equal to the stamp printed on that bargain's wharf
  note, royalty return, and agent advice

Keep `dock_ticket` working; it is still used when a single ticket is
rewritten after a tear.

Cover the new function in `tests/test_slips.py`.
