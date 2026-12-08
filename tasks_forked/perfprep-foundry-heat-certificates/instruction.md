## Issue the mill certificate for a finished heat

`crucible/certificates.py` can already describe a single button (`row_for`) and
print a finished certificate (`render`), but nothing assembles one. The shop
floor still pastes rows together by hand before shipping.

Add `certify_heat(spec_book, spectrometer, heat)` to `crucible/certificates.py`.
It returns a `Certificate` for `heat` judged against the tolerance window of the
heat's own grade.

Behaviour:

* `heat_id` and `grade` on the returned certificate come from `heat`.
* `rows` holds one `CertificateRow` per sample in `heat.samples`, in the same
  order the samples appear on the heat.
* Each row carries the sample's id and position, its per-element `deviations`
  against the grade window, and the matching `in-spec` / `out-of-spec` verdict.
* A heat with no samples yields a certificate with no rows, which is `accepted`.
* If a sample on the heat is not seated on the bench, the `UnknownSample` raised
  by the spectrometer propagates out of `certify_heat`.

The existing tests must keep passing.
