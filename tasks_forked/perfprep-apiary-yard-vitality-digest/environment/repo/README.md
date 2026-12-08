# apiary

Hive telemetry and colony bookkeeping for managed bee yards.

    from apiary import DictTransport, LinkSession
    from apiary.alerts import yard_alarms

    with LinkSession(DictTransport(table)) as session:
        print(yard_alarms(session, yard))

Modules

* `apiary.model`     -- hives, yards, readings
* `apiary.link`      -- frames, transports, `LinkSession`
* `apiary.telemetry` -- conveniences over a session
* `apiary.alerts`    -- alarm rules
* `apiary.roster`    -- frame pressure and supering
* `apiary.vitality`  -- colony vitality scoring

Tests: `python3 -m unittest discover -s tests -t .`
