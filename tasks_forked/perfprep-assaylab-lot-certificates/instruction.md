## Lot certificates

`assaylab` can read a single sample (`assay`) and can run panels against a bench, but
there is no way to turn a whole lot of samples into the certificate that ships with it.

Add `certify_lot(config, samples)` to `assaylab/certificates.py` and export it from
`assaylab/__init__.py`.

`certify_lot` takes a `LabConfig` and any iterable of `Sample` and returns a
`LotCertificate`:

- `rows` is a tuple of `CertificateRow`, one per sample in the lot, ordered by
  `method` and then by `sample_id`. Build each row with the existing `build_row`
  helper so that rounding and flags match the rest of the package.
- `summary` is the roll-up produced by the existing `summarize` helper over those
  rows: each method present in the lot mapped to `{"count": n, "flagged": k}`.
- `passed` is `True` when every row carries the flag `"in"`, and `False` otherwise.

An empty lot yields empty `rows`, an empty `summary` and `passed` set to `True`.

Accepting a generator must work, and a list handed in by the caller must come back
unreordered.
