Add `serving_ticket(lay)` to `ropewalk/tickets.py`.

The serving bench binds worming and parcel against every part of a
lay. It needs a ticket that mirrors the lay tree.

For every node — the cable, each hawser, each strand, and each yarn:

- `mark` is that node's mark
- `fathoms` is the yarn-run of the node: the same figure `yarn_run`
  (or `run_of`) returns for that node
- `share` is the node's fathoms divided by its parent's fathoms.
  The root's share is `1.0`
- `children` is a list of tickets for `node.parts`, in that order

Return the ticket for `lay.root`.

The root ticket's `fathoms` must equal `lay.yarn_run()`. Existing
worming, parcel, heart, and loft helpers must keep their present
behaviour.
