# Reconcile the deferred tray

A ringing session does not settle every record on the spot. A worn ring the
ringer could not read with confidence, a species a trainee would not commit
to, a date argued over at the net ride -- those rows go into the **deferred
tray** instead of the log sheet. Later, once the ringer has checked their
notes and corrected what they can, the office works through the tray and
files whatever the scheme will now take.

Add `reconcile_deferred(station, entries)` to `aviary/intake.py`.

`entries` is the tray: a sequence of rows in the order the office wants to
review them. The function returns a list of `Outcome`, one per row, in the
same order as `entries`.

For a row the scheme accepts, the record is filed with the station and its
outcome is `Outcome(ring, "lodged", reference)`, where `ring` is the
normalised ring number the receipt carries and `reference` is the registry
reference the record was lodged under.

For a row the scheme rejects, nothing is filed and its outcome is
`Outcome(ring, "rejected", reason)`, where `ring` is whatever the row
claimed as its ring (or `None` when the row is not a record at all) and
`reason` is the scheme's own message.

A row the scheme turns down must not stop the rest of the tray being
reviewed and filed. A tray in which every row is turned down still yields
one rejected outcome per row, and an empty tray yields an empty list.
