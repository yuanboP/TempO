# gantry

A small console library: patch a lighting rig, then play cue documents against it.

```python
from gantry import Fixture, Rig, PatchBook, play

rig = Rig().add(Fixture("FOH-1", 1, 1)).add(Fixture("CYC 4", 2, 1, footprint=3))
book = PatchBook(rig)
state = play(book, [{"id": "1", "levels": {"foh 1": 80}}])
```

Designations are matched loosely -- case, spaces, dashes and underscores are
folded away, so `foh 1`, `FOH-1` and `FOH_1` all name the same fixture.

Layout:

* `gantry/naming.py` -- designation folding and address parsing
* `gantry/patch.py` -- fixtures, rigs and the slot tables
* `gantry/targets.py` -- console token resolution
* `gantry/cues.py` -- cue documents and playback
* `gantry/checks.py` -- pre-show checks
* `gantry/console.py` -- operator-facing helpers

Run the tests with `python3 -m unittest discover -s tests`.
