## Inhibit lists on cues

Cue documents currently carry `id`, `levels` and `fade`. Designers have asked for
one more key so a single cue can be reused across venues without editing its
level list:

```json
{
  "id": "12",
  "fade": 4,
  "levels": {"FOH-1": 80, "FOH-2": 80, "BOOM_3": 60, "cyc 4": 45},
  "inhibits": ["FOH-2", "1/11"]
}
```

`inhibits` is a list of **target tokens**. A target token is written the way an
operator types one at the console: either a fixture designation (folded the same
loose way `levels` keys already are) or a `universe/channel` patch address, which
names whichever fixture occupies that address.

Behaviour to add in `gantry/cues.py`:

* `parse_cue` carries the document's `inhibits` entries onto the `Cue` it builds,
  in document order. A document with no `inhibits` key gives an empty list.
* `apply_cue` leaves every inhibited fixture at the level it already holds in the
  incoming state -- the cue's own `levels` entry for that fixture is not written.
  Everything not inhibited behaves exactly as it does today.
* A token that names no patched fixture is ignored.
* Inhibition is per-cue: it applies only while that cue is being played, and
  `play` keeps stepping through the rest of the stack unchanged.

Round trip for the document above, against a rig where `FOH-2` sits at `1/2` and
`BOOM_3` is a four-channel fixture starting at `1/10`, played on top of the state
`[10, 20, 30, 40]`: the result is `[80, 20, 30, 45]`.
