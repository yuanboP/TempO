# moorage

Berth planning for a small tidal marina.

* `moorage.feed` reads the berth table published by the harbour master.
* `moorage.registry` keeps the marina's working copy of that table.
* `moorage.relocation` walks the harbour master's relocation pointers.
* `moorage.manifest` / `moorage.billing` build tonight's paperwork.
* `moorage.harbour` is the booking desk.

Run the tests with `python3 -m unittest discover -s tests`.
