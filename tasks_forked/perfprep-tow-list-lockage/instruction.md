# Pass a tow through a lock chamber

Add `pass_tow(yard, chamber_id, tow)` to `canal.lockage`.

A `Tow` carries an ordered list of `Craft` waiting below the flight.
The named chamber sits on `yard`. Move every craft on the tow through
that chamber.

## Behaviour

- Accept crafts in `tow.crafts` order.
- Return a list of `LockageTicket` values, one per craft, in that same order.
- Each ticket's `craft_id` matches the craft, `chamber_id` matches the
  argument, and `rise` is the chamber's published rise.
- Mark each accepted craft `locked = True`.
- An empty tow returns `[]`.
- Raise `UnknownChamber` when `chamber_id` is not on the yard.
- Raise `AlreadyLocked` when a craft is already locked.
- Raise `DeepDraught` when a craft's draught exceeds the chamber depth.
- Raise `CraftTooLong` when a craft's length exceeds the chamber length.
- Raise `CraftTooWide` when a craft's beam exceeds the chamber beam.
- If a craft cannot pass, raise at that craft. Crafts earlier on the tow
  stay locked; the faulting craft stays unlocked.

`LockYard`, `Tow`, `Craft`, `LockageTicket`, and the faults above are
already defined by the package.
