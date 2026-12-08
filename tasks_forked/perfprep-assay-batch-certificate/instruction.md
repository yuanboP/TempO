# Batch certificates

Right now the laboratory issues certificates one specimen at a time. The front
counter calls `assaylab.certificate.certify_specimen` for a walk-in, and analysts
working a whole lot go through `assaylab.worksheet`. Clients who consign an entire
lot are asking for one certificate that covers the lot instead of a stack of
loose slips.

Add `batch_certificate(batch, calibration=None)` to `assaylab/certificate.py`.

Behaviour:

- It takes a `Batch` and returns the standard certificate envelope for that lot:
  the same shape `envelope()` produces, with `lot`, `specimens`, `count`,
  `mean_grade`, `spread` and `flagged`.
- Each entry in `specimens` is the same record the laboratory would issue for
  that specimen on its own, and the entries keep the batch's order.
- An explicit `calibration` applies to every specimen in the lot; when it is
  omitted the bench's default calibration applies.
- An empty batch yields an envelope with `count` 0, `mean_grade` 0.0, `spread`
  0.0 and no flagged tags.

The existing test suite must keep passing.
