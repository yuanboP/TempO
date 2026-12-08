## Seasonal water budget per zone

Operators planning a season need to know how much water each bed will get
before they commit to a schedule.

Add to `dripline/reports.py`:

```python
season_budget(source, zone_ids, weeks=1) -> dict
```

It returns a dict mapping every zone id in `zone_ids` to the litres that zone
will deliver over `weeks` whole weeks, rounded to two decimal places.

- A zone's weekly litres are its total open minutes across the week
  multiplied by the flow rate reported by `dripline.hardware.flow_lpm`.
- Multiply by `weeks` to get the season figure.
- A zone id that `source` does not declare contributes `0.0`; it still appears
  as a key in the result.
- The keys of the result are exactly the ids passed in `zone_ids`.
- `weeks` defaults to `1`.

Example, against the spring schedule in the tests::

    season_budget(source, ["hedge-row", "roof-planter"], 2)
    {'hedge-row': 135.0, 'roof-planter': 0.0}

Leave the existing tests passing.
