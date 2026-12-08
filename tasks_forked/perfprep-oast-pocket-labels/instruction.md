# Pocket labels

When dried hops leave the oast they are sewn into cloth pockets. Each
pocket carries a label so the factor can read the lot without opening it.

Implement `pocket_labels(lots)` in `oast/pockets.py`.

Given a sequence of `Lot` values, return a list of dictionaries, one per
lot that has a card in the merchant book, in the same order as `lots`.

Each dictionary has exactly these keys:

- `lot_id`: `lot.lot_id`
- `variety`: the common name on the merchant card
- `alpha`: the alpha-acid band on the card
- `oils`: the oil profile on the card
- `floor`: the kiln floor named on the card

Skip any lot whose variety is not in the merchant book. Do not raise.
Ignore fields on `Lot` that the label does not need.

Build each dictionary with `stitch_label`.

A `Lot` is the dataclass in `oast.models`. Variety codes match those
used elsewhere in the package (`FUG`, `GLD`, `CSC`, and the rest).
Common names such as `Fuggle` also resolve.
