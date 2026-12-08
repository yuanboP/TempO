Add a foot-passenger report to the audit module.

`slipway.audit` can already replay the journal, find when a vessel first moved, and
list the vessels that appear. Add a function

    foot_passengers(terminal)

which returns a dict with exactly these four keys, counting the passenger services --
both `ferry` and `foot-ferry` movements. Freight, tugs and service vessels must not
contribute:

    {"arrivals": ..., "arrived": ..., "departures": ..., "departed": ...}

`arrivals` and `departures` count sailings; `arrived` and `departed` count passengers.
The figures are cumulative for the life of the terminal, so a vessel that has already
sailed away still counts. A terminal that has recorded nothing reports four zeroes.

Keep the existing functions unchanged and the existing test suite passing.
