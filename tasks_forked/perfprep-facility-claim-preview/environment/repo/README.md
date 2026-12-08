# zonecast

Name the points on a site, decide who owns them.

A **zone address** is a slash separated path naming one physical point:

```
north/riser-3/valve/07
```

A **rule sheet** declares which handler owns which addresses:

```python
from zonecast import load_sheet, Dispatcher

registry = load_sheet({
    "rules": [
        {"pattern": "north/riser-3/valve/:point",
         "handler": "north_riser_valves", "channel": "control"},
        {"pattern": "north/:riser/valve/:point",
         "handler": "valves", "channel": "control"},
        {"pattern": "roof/:unit/**",
         "handler": "roof_units", "channel": "telemetry"},
    ]
})

dispatcher = Dispatcher(registry, handlers)
dispatcher.send("north/riser-3/valve/07", {"position": 0.4})
```

## Pattern segments

| segment  | claims                              | captures       |
| -------- | ----------------------------------- | -------------- |
| `valve`  | exactly that segment                | nothing        |
| `:point` | one segment                         | under `point`  |
| `*`      | one segment                         | nothing        |
| `**`     | every remaining segment; closes the pattern | nothing |

## Resolution

A registry settles its rules into bindings as they are registered and keeps
them in resolution order: patterns made of heavier segments are tried first
(a literal outweighs `:name`, which outweighs `*`, which outweighs `**`), and
registration order breaks ties. `Registry.resolve` walks that order and hands
back the first binding that claims the address, together with the parameters
the pattern read out of it.

## Modules

| module        | holds                                                     |
| ------------- | --------------------------------------------------------- |
| `pattern.py`  | the pattern grammar and the matchers it produces           |
| `bindings.py` | `Rule`, `Binding`, and the `Registry` that resolves        |
| `loader.py`   | reading a rule sheet, and checking it against its examples |
| `dispatch.py` | handing payloads to the handler an address names           |
| `report.py`   | read only views for operators looking at a site            |

## Tests

```
python3 -m unittest discover -s tests -t .
```
