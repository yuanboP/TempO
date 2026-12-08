# apiary

Books for a beekeeping co-operative: yards, hives, the events that happen in
them, and the paperwork the regional registry wants for each one.

    apiary/model.py      the things we keep books on
    apiary/records.py    the record shapes the registry understands
    apiary/registry.py   the registry client
    apiary/filing.py     lodging a season's paperwork
    apiary/enrolment.py  bringing a yard onto the register
    apiary/manifest.py   the haulage note that travels with a moved hive

    python3 -m unittest discover -s tests -t .
