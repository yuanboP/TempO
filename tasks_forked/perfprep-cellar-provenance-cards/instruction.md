# Provenance cards for the whole cellar

The cellar master wants a single printable run of **provenance cards** -- one card
per bottle currently shelved anywhere in the cellar -- so a card can be slipped
under each bottle during the annual walk-through.

Add a method `provenance_cards()` to `Cellar` (in `cellar/cellarbook.py`).

It takes no arguments and returns a `list` of `dict`s, **sorted ascending by
bottle code**. There is exactly one card per bottle in the cellar. A rack that
currently holds no bottles contributes no cards.

Each card has exactly these eight keys:

| key         | value                                                          |
|-------------|----------------------------------------------------------------|
| `code`      | the bottle's code                                              |
| `vintage`   | the bottle's vintage (int)                                     |
| `varietal`  | the bottle's varietal                                          |
| `rack_id`   | the id of the rack the bottle sits in                          |
| `aisle`     | that rack's aisle                                              |
| `position`  | the bottle's 1-based position within its rack                  |
| `card_ref`  | `"<rack_id>/<position>"` with the position zero-padded to two digits, e.g. `"S1/07"` |
| `rack_seal` | the rolling seal of the rack the bottle sits in                |

`rack_seal` must be the seal of the bottle's whole rack as the rest of the cellar
book reports it -- a card and `export_rack()` for the same rack must show the same
seal string.

Nothing else about the package should change; the existing tests must still pass.
