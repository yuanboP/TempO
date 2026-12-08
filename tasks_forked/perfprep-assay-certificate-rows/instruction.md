## Certificate rows

`assaylab.reports` can already lay a batch out as a table of rows. The
certificate of analysis needs the other shape: one labelled record per sample,
carrying only the analytes a client's profile asks for.

Add `certificate_rows(layout, readings, profile)` to `assaylab/reports.py`.

It returns a list holding one `dict` per reading, in reading order. Each dict
has:

* `"sample"` -- the reading's `sample_id`;
* one entry per code in `profile.codes`, keyed by the code **exactly as the
  profile spells it** (`"copper"` stays `"copper"`, it does not become `"Cu"`).

Each value is that reading's stored value for the channel, put into the
channel's reporting form: multiplied by the channel's `factor` and rounded to
the channel's `decimals`, as an `int` when `decimals` is `0`. A stored value of
`None` becomes the string `"n/d"`.

A profile code that the layout does not carry raises `UnknownChannel`, the same
error the rest of the module raises for an unrecognised code.

Example, against a profile of `("gold", "As_ppm")`:

```python
[{"sample": "A1", "gold": 1.23, "As_ppm": 17},
 {"sample": "A2", "gold": "n/d", "As_ppm": 3}]
```
