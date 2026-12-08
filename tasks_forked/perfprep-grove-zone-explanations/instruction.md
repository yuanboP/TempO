## Per-zone explanations for a cycle

`grove.scheduler` tells an operator *what* each bed will do this cycle, but not
*why*. Growers reviewing a plan want to see which line of their ruleset decided
each bed, so they can correct the ruleset rather than guess at it.

Add a module level function to `grove/scheduler.py`:

    explain_zones(zones, readings) -> list[dict]

`zones` is a list of `grove.zones.Zone`. `readings` maps zone id to a
`grove.zones.Reading` and has an entry for every zone given.

Return one dict per zone, in the order the zones were given:

| key | value |
| --- | --- |
| `"zone"` | the zone's id |
| `"clause"` | 0-based index of the clause that held, or `-1` when no clause held and the `otherwise` action was used |
| `"action"` | `"water"` or `"hold"` |
| `"minutes"` | run time in minutes, `0` for `hold` |
| `"terms"` | the written source text of each term in the clause that held, in the order it was written; `[]` when `"clause"` is `-1` |

For example, a bed whose first clause reads
`when moisture < 30 and temp > 18 then water 6` and whose reading satisfies it
yields `{"zone": "A1", "clause": 0, "action": "water", "minutes": 6,
"terms": ["moisture < 30", "temp > 18"]}`.

The action and run time reported for a zone must agree with what
`Scheduler.plan_cycle` produces for the same zones and readings.

The existing tests must still pass.
