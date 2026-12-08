Add a lockage docket builder in `lockside/docket.py`.

Expose `build_docket(chamber, office, cottage)` returning a `list` of `DocketEntry`.

Define `DocketEntry` in the same module as a dataclass with fields `craft_id: str`, `chamber_id: str`, and `direction: str`.

A docket for `chamber` lists every craft that should be locked through on this watch:

- include craft whose `pound_id` equals the chamber's `upstream_id`
- omit craft that are already inside a chamber (`chamber_id` is not `None`)
- omit craft whose `beam_m` is greater than `chamber.max_beam_m`
- omit craft whose `draft_m` is greater than `chamber.max_draft_m`
- sort remaining craft by `hailed_at` ascending, then by `id` ascending
- each entry's `craft_id` is the craft's id, `chamber_id` is the chamber's id, and `direction` is `"descend"`

Leave the rest of the package unchanged.
