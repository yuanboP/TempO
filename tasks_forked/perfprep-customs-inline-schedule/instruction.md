## Assess a shipment against schedule text

Brokers regularly work from a draft schedule that a client has pasted into a
ticket, or from a revision of a filed schedule that has not been registered
yet. Today the only way to assess against such text is to register it under a
made-up name first, which pollutes `Registry.names()` and the audit stamps.

Add a method to `Engine`:

```python
engine.assess_text(source, shipment)
```

* `source` is a schedule source string in the same form as the entries in
  `tariff/schedules.py`.
* `shipment` is the same mapping that `Engine.assess` accepts.
* It returns the same `Assessment` that `Engine.assess` would return if the
  source had been registered and looked up by name.

Behaviour to preserve:

* The returned `Assessment.schedule` is the title declared by the `schedule`
  header in `source`.
* A malformed source raises `grammar.ScheduleError`, exactly as
  `compile_source` does today.
* Calling `assess_text` must not change what `Registry.names()` returns, and
  must not change the output of `audit.registry_stamps`.
* If the caller passes text that differs from text passed earlier, the
  assessment reflects the text that was passed, not the earlier text. Sources
  that differ only in comments and whitespace describe the same schedule.
* `Engine.assess` and the manifest helpers keep working unchanged.
