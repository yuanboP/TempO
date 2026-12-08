## Certificates for a whole run

`caliper.certificates` can currently only certify one reading at a time. The
bench operators submit a run of readings taken back-to-back on the same
instrument and want the paperwork for the run in one go.

Add `certify_batch(model_id, readings)` to `caliper/certificates.py`.

Behaviour:

* It returns a `list` with one certificate per reading, in the same order the
  readings were given.
* Each certificate is exactly what `certify_reading` produces for that reading,
  with one extra key `"sequence"` holding the reading's 1-based position in the
  run.
* An empty run returns an empty list.
* A reading naming a channel the model does not publish keeps the same
  `"unspecified"` treatment it gets today.
* A model with nothing published raises `caliper.errors.UnknownModel`, as the
  rest of the package does.

The existing tests must keep passing.
