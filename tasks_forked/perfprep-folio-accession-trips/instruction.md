Add a trip loader to the trips module.

`folio.trips` can already put one item on a cart, measure how tall a trip's stack
is, and list the sections a trip visits. Add a function

    load_trip(cart, items)

which puts every item of a trip onto the cart, in the order given, and returns the
slot each item came to rest in -- a list of cart depths, one per item, in the same
order.

Slots are counted from the bottom of the cart, so the first item of a trip loaded onto
an empty cart lands in slot 0. The cart must end up holding the items in the order
given. An empty trip loads nothing and returns an empty list. A trip that does not fit
raises `CartFull`, and in that case the cart must be left as it was.

Keep the existing functions unchanged and the existing test suite passing.
