# Bed report

Staff walk the glasshouse a bed at a time. Right now the only thing that looks
at a whole bed is `glasshouse.schedules.run_cycle`, and that opens every valve
on the way past, which is not something anyone wants to do in order to read a
clipboard.

Add a read only bed report to the controller.

## What to add

`Controller.bed_report(bed_id)` in `glasshouse/controller.py`.

## Behaviour

- Returns a `list` of `glasshouse.readings.ZoneReading` tuples, one per zone of
  the bed: the zone id, the zone's tap, the moisture at that tap and the valve
  position at that tap.
- The list is ordered by zone id, ascending. The estate file does not list
  zones in that order.
- Zones whose `state` is `"dormant"` are left out of the report. A bed whose
  zones are all dormant reports an empty list.
- Nothing in the report may move a valve: positions read back exactly as they
  were before the call.
- An unknown bed id raises `glasshouse.manifolds.UnknownBed`, the same way the
  rest of the module does.

## Example

```python
>>> controller = Controller(build_registry())
>>> report = controller.bed_report("south-house")
>>> report[0].zone_id
'z034'
>>> len(controller.bed_report("cold-frame"))
0
```
