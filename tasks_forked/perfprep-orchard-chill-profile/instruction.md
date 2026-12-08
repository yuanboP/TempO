## Chill profile for the planted blocks

`grovekeep.plans` should grow a function `chill_profile(session)`.

It returns one entry per block held by the session, sorted by block id, as a list
of dicts with these keys:

- `block` -- the block id
- `variety` -- the variety code recorded against that block
- `chill_hours` -- the chill-hours figure from the catalogue record for that
  variety code, or `None` when the catalogue carries no record under that code

Every block appears in the result. A block planted with a variety code the
catalogue does not carry is still listed, with `chill_hours` set to `None`.

Example:

    session = GroveSession(CatalogueLink(fixtures.demo_store()), fixtures.demo_blocks(7))
    chill_profile(session)[6]
    {"block": "B007", "variety": "XX-000", "chill_hours": None}
