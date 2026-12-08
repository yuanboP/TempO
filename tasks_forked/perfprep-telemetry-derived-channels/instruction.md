# Derived channels

`FrameDecoder` emits one `Reading` per layout channel (or per name in `select`).
Captures increasingly carry quantities that are not on the wire at all: a cell
spread, a dew point, a bay average.  Today callers recompute those by hand after
decoding, which means they have to know the wire order themselves.

Teach `FrameDecoder` to emit them directly.

## What to add

In `sondelink/decode.py`, add a `Derived` spec with fields in this order:

```python
Derived(name, unit, sources, fn)
```

* `name` -- the name the emitted reading carries
* `unit` -- the unit the emitted reading carries
* `sources` -- names of layout channels, in the order `fn` wants them
* `fn` -- a callable taking one argument per source

and give `FrameDecoder` a third parameter:

```python
FrameDecoder(layout, select=None, derived=())
```

## Behaviour

* `decode(frame)` returns the readings it returns today, followed by one reading
  per entry of `derived`, in the order the specs were given.
* A derived reading's value is `fn(*values)`, where `values` are the values of
  `sources` in the order named, converted exactly as a reading for that channel
  would be converted (the channel's own gain and offset applied).
* A derived reading's `name` and `unit` come from the spec, not from any source.
* `sources` always name channels of the layout.  A derived channel may not be
  used as another derived channel's source.
* If a source names a channel the layout does not carry, constructing the
  `FrameDecoder` raises `UnknownChannel`.  Nothing is raised later, while
  decoding.
* A spec with no sources is legal; `fn` is then called with no arguments.
* `decode_all` returns the same readings `decode` does, per frame.
* With `derived` empty or omitted, output is exactly what it is today.

`sondelink/decode.py` is the only module that needs to change.
