## Forage outlook on yard notices

`yard_notices(apiary)` in `apiary/notices.py` builds one `Notice` per subscription,
in subscription order. Beekeepers have asked for the notice to say when their hive's
yard will not be carrying its weight.

Add a field `shortfall_days` to `Notice`, placed after `frames`:

- it is a tuple of day numbers, ascending, with no repeats;
- a day is in the tuple when the forage available in the notice's yard on that day is
  strictly less than the hive's `demand`;
- the days considered are exactly the days of the bloom horizon (`apiary.bloom.HORIZON`
  days, numbered from 0);
- a yard with no forage at all on a day counts as 0 forage on that day, so such a day is
  a shortfall day for any hive with a positive demand.

Every other field of `Notice`, and the order of the returned notices, stays as it is.
