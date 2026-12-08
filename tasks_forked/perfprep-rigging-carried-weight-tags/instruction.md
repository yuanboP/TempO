# Carried weight on the truss tags

`rigging.labels.render_labels` prints the tags the crew cable-ties to the truss
before a rig goes up. Today a cluster tag names the cluster and the rating of the
hoist it flies from. The deck crew have been reading the carried weight off the
hang plan and writing it on by hand.

Print it instead. Every **cluster** line gains a third field:

```
<indent><name> :: hoist <rating> kg :: carrying <weight> kg
```

`<weight>` is the total kilograms hanging at and below that cluster -- every
fixture underneath it, dressed as it will fly -- written to one decimal place
(`"%.1f"`). The `hoist <rating> kg` field keeps its current `%g` formatting.

Fixture lines are unchanged. So are the indentation, the set of lines and the
order they come out in.

## Example

A two-lamp cluster on a 90 kg hoist:

```
upstage :: hoist 90 kg :: carrying 11.9 kg
  - u1 [par-64]
  - u2 [par-64]
```

Nested clusters carry everything below them, not just their own lamps:

```
house :: hoist 400 kg :: carrying 105.9 kg
  downstage :: hoist 180 kg :: carrying 44.2 kg
    - d1 [spot-1200]
    - d2 [wash-575]
  sides :: hoist 120 kg :: carrying 54.4 kg
    boom-sl :: hoist 40 kg :: carrying 20.4 kg
      - s1 [profile-750]
    boom-sr :: hoist 40 kg :: carrying 34.0 kg
      - s2 [profile-750]
      - s3 [blinder-4]
  - h1 [haze-mini]
```

The package's existing tests must still pass.
