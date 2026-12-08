## Shade cards for a whole palette

`tintworks.cards` prints a strip for one shade at a time. The dye floor has
asked for a single card that covers a whole palette instead.

Add `shade_card(pool, palette)` to `tintworks/cards.py`.

- `pool` is a `VesselPool`. `palette` is a sequence of `Recipe`.
- Return a list of `CardEntry`, one per shade, in the order the palette gives
  them.
- `entry.name` is the recipe's name.
- `entry.reading` is what `mixing.charge_all` reports for that recipe when the
  vessel holding it has had nothing else charged into it.
- A recipe with no parts gets no entry. The house book carries a few
  placeholder shades and they should not appear on a card.
- The readings follow the rack the card is drawn against, so a wider rack gives
  different numbers for the same palette.
- `shade_card` must not modify `palette`, and calling it twice with the same
  palette must give the same card both times.

The existing tests under `tests/` must still pass.
