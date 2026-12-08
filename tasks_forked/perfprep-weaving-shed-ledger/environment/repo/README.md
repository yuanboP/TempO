# loomworks

Drafting tools for shaft looms.

    from loomworks import patterns, report

    draft = patterns.point_twill()
    print(report.summary(draft))

Modules
-------

* `draft`     -- the `Draft` value type and its validation
* `shed`      -- shed tables, built from a draft
* `loom`      -- walking a dressed loom through a draft
* `query`     -- single answers for the shell command and the viewer
* `report`    -- digests a weaver reads before warping
* `patterns`  -- drafts that ship with the package

Run the tests with `python3 -m pytest`.
