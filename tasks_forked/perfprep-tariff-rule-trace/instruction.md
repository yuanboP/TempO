## Rule trace for a shipment

Rating desk cannot tell customers why a shipment came back on the tariff it did.
Add a trace to `haulage/rulebook.py`.

### `TraceEntry`

A dataclass importable from `haulage.rulebook`, with these fields in this order:

- `code: str` -- the rule's code
- `lane_match: bool` -- the rule's selector matches the shipment's lane
- `service_match: bool` -- the rule accepts the shipment's service
- `weight_match: bool` -- the shipment's weight is at or above the rule's minimum
- `applied: bool` -- this is the rule `quote()` returns for the shipment

### `Rulebook.trace(shipment)`

Returns a list holding one `TraceEntry` per rule in the rulebook, in rulebook
order. Every rule appears, whether or not it matched anything. `applied` is
`True` for at most one entry: the first rule whose three checks are all `True`.
When no rule qualifies, every entry has `applied` set to `False`.

Existing behaviour is unchanged: `trace()` must agree with `quote()` on which
rule wins, and `quote()` itself keeps returning what it returns today.

### Example

```python
book = Rulebook(load_rules())
entries = book.trace(Shipment("R1", "US-CA", "US-NV", "ground", 10.0))
[e.code for e in entries if e.applied]        # ["DOM-WEST-B1"]
[e.code for e in entries if e.lane_match][:1] # ["DOM-WEST-B4"]
```
