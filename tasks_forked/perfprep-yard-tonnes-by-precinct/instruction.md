# Tonnes by precinct

Inbound tickets on a `YardSheet` are assigned to windrow lots. Each lot
sits in a precinct. The yard now needs inbound tonnage rolled up by
precinct rather than by lot.

Add `tonnes_by_precinct(sheet)` in `tipyard/reports.py`.

## Behaviour

- Argument: a `YardSheet` produced by `compile_sheet`.
- Return a `dict` mapping precinct name (`str`) to total tonnes (`float`).
- A ticket contributes to the precinct of its lot.
- Tickets whose origin does not resolve to a lot are omitted.
- If two lots share a precinct, add their tonnes together.
- Precincts appear in the order their lots first appear on the sheet
  (the order of `lot_labels` / `lot_precincts`, taking a precinct the
  first time it is seen).
- Omit precincts whose total is 0.
- Do not mutate the sheet.

## Example

```python
from tipyard.models import Ticket
from tipyard.sheet import compile_sheet
from tipyard.reports import tonnes_by_precinct

tickets = [
    Ticket("a", "Ash Meadow", 2.0, 0.4),
    Ticket("b", "Cinder Lane", 1.0, 0.3),
    Ticket("c", "Brook Cut", 3.0, 0.5),
    Ticket("d", "nowhere", 8.0, 0.1),
]
sheet = compile_sheet(tickets)
tonnes_by_precinct(sheet)
# {"north-ridge": 5.0, "mill-hollow": 1.0}
```

Ash Meadow and Brook Cut both resolve to lot `W-12` in `north-ridge`.
Cinder Lane resolves to lot `W-07` in `mill-hollow`. The unresolved
ticket is dropped.

A second case, two lots in the same precinct:

```python
tickets = [
    Ticket("a", "Cinder Lane", 1.5, 0.2),
    Ticket("b", "Kiln Row", 2.5, 0.3),
    Ticket("c", "Holly Rise", 0.5, 0.1),
]
tonnes_by_precinct(compile_sheet(tickets))
# {"mill-hollow": 4.0, "north-ridge": 0.5}
```
