# loomworks

Drafting, sett planning and run reports for an eight-shaft jacquard shop.

    python3 -m unittest discover -s tests -t . -v

Layout:

* `loomworks/drafts.py`    -- drafts and the shed plans compiled from them
* `loomworks/registry.py`  -- the shop's draft registry
* `loomworks/runs.py`      -- runs and picks
* `loomworks/samples.py`   -- sample drafts and runs
* `loomworks/scheduler.py` -- beat ordering
* `loomworks/warping.py`   -- reed and beam arithmetic
* `loomworks/preview.py`   -- ascii preview of a single draft
* `loomworks/reports.py`   -- run reports
