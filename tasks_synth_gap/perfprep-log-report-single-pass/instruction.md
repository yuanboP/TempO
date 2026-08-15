Add a function `summarize(path)` to `loglens/stats.py` that reports several statistics about one log file at once. It returns a dict with exactly these keys:

* "entries": the total number of entries in the log, as an int.
* "levels": a dict mapping each level that appears in the log to its count, with keys in alphabetical order.
* "services": a dict mapping each service that appears in the log to its number of entries, with keys in alphabetical order.
* "busiest_hour": the hour of day (0-23) with the most entries; when several hours tie, the smallest of them; None when the log has no entries.
* "span": a tuple (first, last) of the earliest and latest timestamps in the log, as datetime objects; None when the log has no entries.

Malformed lines are ignored, the same way the rest of the library ignores them. Passing a path that does not exist raises FileNotFoundError.
