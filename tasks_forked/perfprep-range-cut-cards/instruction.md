Add `cut_cards(book, codes)` to `rangebook/cards.py`.

The function accepts a `RangeBook` and a sequence of brand codes. It
returns one cut card per requested code, in the same order. A code that
appears more than once yields one card per appearance.

A card is a dict:

- always includes `code` (the requested brand code) and `present` (bool)
- when the brand is recorded in the book: `iron`, `position`,
  `earmarks` (a list of `{"ear", "style"}` in field-roll order),
  `owner`, and `ranch`
- when the brand is not recorded: only `code` and `present`

Follow the types and field names already used by this package. Existing
tests must keep passing.
