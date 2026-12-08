Add `MaltHouse.fill_from_dray(dray, cistern)` so a haulier's dray can be taken in at the cistern.

- `dray` is a `Dray` with a `haulier`, a `maltster`, and a sequence of `sacks`.
- Return a `DrayNote` whose `slips` holds one `Slip` per sack, in the same order as `dray.sacks`.
- Each slip's `ticket` equals that sack's `ticket`, and each slip's `cistern` is the cistern argument.
- After a successful call, `house.held(ticket)` returns that sack for every ticket on the dray.
- An empty dray whose maltster is on the house books, given a known cistern, returns a `DrayNote` with no slips and leaves the clerk's steeps unchanged.
- A dray may carry mixed varieties, moisture figures, and maltsters, so long as every maltster is already on the house books.
- Raise `UnknownCistern` if `cistern` is not one of the house cisterns.
- Raise `UnknownMaltster` if the dray's maltster is not on the house books, or if any sack's maltster is not on the house books.
- Raise `LightSack` if any sack's weight in stones is not positive.

`Dray`, `DrayNote`, `Slip`, `UnknownCistern`, `UnknownMaltster`, and `LightSack` are already defined in the package.
