# Grower-written kiln cards

Receiving tickets sometimes carry a kiln card written on the ticket instead of a folio name.

Add `Deck.dry_scrawl(scrawl: str, lot: HopLot) -> DryRecord`.

- `scrawl` is card text in the same language as folio entries (`hold`, `ramp`, `air`, comments).
- The record must be identical to the record produced by storing that text under a folio name and calling `dry_named` with that name and the same lot.
- The caller must not have to add the scrawl to the folio first.
- A deck is used for a whole shift and will see the same written card on later tickets for other lots.
- Invalid card text must raise `MalformedCard`, matching `transcribe_card`.
