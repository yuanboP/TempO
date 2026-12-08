# Jointing ticket

Add `jointing_ticket(cask)` in `rivenloft/tickets.py`.

The jointer needs a ticket that lists the dressed run of every piece
in a cask: the cask itself and every nested cant, cluster, and heading.

- Take the root `Piece` of a cask.
- Return a dict mapping each `piece.mark` to that piece's dressed run
  (an `int`).
- Include the root and every nested piece yielded by `walk_pieces`.
  Marks on a given cask are unique.
- The dressed run of a piece is the total calipered length of every
  stave that sits on that piece or on any piece beneath it. It is the
  quantity `run_of` returns for the same piece.
- Do not modify stave records. Writing `Piece.run` is allowed.
- `hoop_order`, `heading_blank`, `croze_check`, `grain_flags`, and
  `loose_cluster_run` must keep their current results.
