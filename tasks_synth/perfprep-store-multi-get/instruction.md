Add a record listing.

`kvclient.render` can already render one record given its owner, a heading, and the
titles of a list. Add a function

    listing(client, records)

which returns one rendered line per record, in order, using `line(record, owner)`
where the owner is the entity stored under the record's first reference.

A record with no references, or whose first reference is not in the store, is
rendered with `None` as its owner. Several records may share an owner. An empty
record list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
