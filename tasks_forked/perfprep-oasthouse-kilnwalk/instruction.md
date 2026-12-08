# Kiln-walk cards

The dryer walks the kiln during a cure and takes a card at every
station they stop at.

Implement `cards_for_cure(slip_text, stations)` in the `oast.walk`
module.

- `slip_text` is a grower slip written in the house slip language
  used elsewhere in this package.
- `stations` is a sequence of `Station` values from `oast.cards`.
  A walk visits several stations and presents the same slip at
  each stop.

Return a list of `Card` values from `oast.cards`, one per station,
in the same order, each filled as follows:

- `lot` from the slip LOT clause
- `variety` from the slip VARIETY clause
- `floor`, `hour`, and `cowl_point` from the station
- `moisture_in` from the slip MOISTURE in clause (integer)
- `cure` from the slip CURE clause
- `finishing` is True when the station floor equals the slip FINISH floor

A card that names the wrong lot, variety, moisture, cure, or finish
flag is wrong even if the station fields are copied through.
