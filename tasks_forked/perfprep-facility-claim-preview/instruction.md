## Preview which declarations claim a batch of addresses

When a site is commissioned the field team hands us a list of zone addresses and
asks, for each one, which declarations in the sheet claim it. `report.trace`
answers that for a single address and reports only the declaration the registry
settles on, so an operator cannot see the ones sitting behind it.

Add `preview_claims(registry, addresses, only=None)` to `zonecast/report.py`.

### Result shape

Return a list with one entry per address, an entry being:

```python
{"address": "north/riser-3/valve/07",
 "claims": [
     {"handler": "north_riser_valves", "channel": "control",
      "params": {"point": "07"}},
     {"handler": "valves", "channel": "control",
      "params": {"riser": "riser-3", "point": "07"}},
 ]}
```

### Behaviour

- Entries come back in the same order as `addresses`, and an address that
  appears twice in the input gets two entries.
- `claims` holds every declaration that claims the address, not just the one
  `Registry.resolve` would settle on.
- Claims are listed in the order the sheet declares them, the order
  `handler_table` uses -- not in resolution order.
- `params` is what that declaration's pattern read out of the address, and is
  `{}` for a pattern that names no parameters.
- An address that no declaration claims still gets an entry, with `claims` set
  to `[]`.
- `only`, when given, is a zone-address pattern. Addresses it does not claim are
  left out of the result altogether -- no entry at all, not an empty one. When
  `only` is `None` every address gets an entry.
- `address` is echoed back exactly as it was given.

The package's existing tests must keep passing.
