Add `coupes_by_cant(sale)` in `underwood/sale.py`.

Given an opened `Sale`, return a dictionary that maps each cant name to the
coupe tags sitting on that cant. A coupe belongs to the cant its scribe
resolves to on the sale's mark-roll.

- Cants appear in the order they first occur on the sale.
- Tags within a cant appear in sale order.
- Cants that have no coupe on this sale are omitted.
- Each value is a list of `Coupe.tag` strings.
- An empty sale yields an empty dictionary.

Leave `open_sale` and the existing roster helpers unchanged.
