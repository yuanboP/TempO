# Draft a brewery transfer ticket

The brewery sends grower marks for hop pockets it wants pulled off the cooling floor.

Add `draft_transfer(floor, requested)` to `oast/ticket.py`.

- `floor` is a `CoolingFloor`.
- `requested` is a list of `GrowerMark` values.

Return a list of `TransferLine` objects (the dataclass is already defined in that module), one entry per requested mark, in the same order as `requested`.

For each mark:

- If a pocket hanging on the floor carries that grower mark, set `present=True` and copy `pocket_id`, `bay`, and `moisture` from that pocket.
- If no such pocket is hanging, set `present=False` and set `pocket_id`, `bay`, and `moisture` to `None`.

A mark may appear more than once in `requested`. Answer each appearance from the floor as it currently hangs; the same pocket may be named on more than one line.

Do not add, remove, or reorder pockets on the floor.

Stamps on the burlap are written `HOUSE/YEAR/LOT`. House names on the stamp are not always the canonical house stored on a `GrowerMark` — parse them the way the rest of this package already parses stamps.
