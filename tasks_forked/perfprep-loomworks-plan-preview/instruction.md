# Plan preview rows

`loomworks/preview.py` can describe a single spec as a line of text. The floor
crew now wants the whole plan laid out before anyone touches the frame.

Add to `loomworks/preview.py`:

```python
@dataclass(frozen=True)
class SpecStatus:
    handle: str
    state: str
    delta: int
    position: object
```

and `preview_plan(frame, plan)`, which returns one `SpecStatus` per entry of
`plan.specs`, in plan order. Nothing on `frame` may be modified.

For each spec, `handle` is always the spec's own handle in canonical form.
Resolve the row like this:

- If the spec's handle is mounted on the frame, then `state` is `"hold"` when
  the mounted strand's tension already equals the spec's tension, and
  `"retension"` otherwise. `delta` is the spec's tension minus the mounted
  strand's tension, and `position` is that strand's position.
- Otherwise, if the spec names a `supersedes` handle and *that* handle is
  mounted, `state` is `"swap"`, `delta` is the spec's tension minus the
  superseded strand's tension, and `position` is the superseded strand's
  position.
- Otherwise `state` is `"mount"`, `delta` is the spec's tension, and `position`
  is `None`.

Handles resolve the same way the rest of the package resolves them: spacing,
letter case, a `warp/` prefix and shaft aliases such as `W-001/B` all name the
strand they belong to.

Also add `preview_counts(frame, plan)`, returning a dict mapping each of
`"hold"`, `"retension"`, `"swap"` and `"mount"` to how many rows carry that
state. States with no rows must still appear, with a count of `0`.

Leave `describe_spec` as it is.
