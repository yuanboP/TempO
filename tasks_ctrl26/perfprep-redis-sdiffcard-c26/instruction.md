Working in `/app/redis`, add an `SDIFFCARD` command with this syntax:

`SDIFFCARD numkeys key [key ...] [LIMIT limit]`

The command returns the cardinality of the set difference. `LIMIT 0` means unlimited; for a positive limit, return at most that limit. Preserve Redis's normal behavior for missing keys and wrong-type keys. Validate `numkeys`, `LIMIT`, and option syntax consistently with the existing set-cardinality commands. Register the command completely, including command metadata and key extraction, and add relevant tests.
