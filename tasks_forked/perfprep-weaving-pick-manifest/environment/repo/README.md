# loomworks

Drafting and weaving of shaft-loom cloth.

    from loomworks import twill_draft, render_grid

    draft = twill_draft("bird-eye", shafts=4, ends=32, picks=32)
    for row in render_grid(draft):
        print(row)

Modules:

- `loomworks.draft` -- the `Draft` record and a couple of stock drafts
- `loomworks.compile` -- turns a draft into a `LiftPlan`
- `loomworks.probe` -- single-pick lookups for inspecting a draft
- `loomworks.render` -- text pictures of the cloth
- `loomworks.loom` -- driving a loom through a draft
- `loomworks.report` -- whole-draft figures

Run the tests with `python3 -m unittest discover -s tests -t .`.
