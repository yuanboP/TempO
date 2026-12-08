# Berthing notices

The dockhands want a printed notice for every vessel waiting in the arrival
queue, so implement `build_notices(harbour)` in `moorage/notices.py`.

Return a list of `Notice` objects, one per vessel in `harbour.queue`, in queue
order. For each vessel:

* Resolve `vessel.berth_id` through the harbour master's relocation pointers to
  the berth the vessel will actually lie in.
* `call_sign` is the vessel's call sign.
* `berth_id` is the resolved berth id, and `pier` is that berth's pier.
* `state` is:
  * `"holding"` when the berth id does not resolve to a live berth, or the
    berth it resolves to is out of service. For a holding notice `berth_id` and
    `pier` are both `None`.
  * `"aground"` when the resolved berth's `max_draft_m` plus the harbour's
    `tide_m` is less than the vessel's `draft_m`.
  * `"alongside"` otherwise.

Leave the rest of the package alone.
