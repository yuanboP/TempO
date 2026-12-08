## Revaluation notices

Every revaluation cycle the office posts a notice to each ratepayer on the roll. The
notice tells them which valuation band their parcel landed in and how many of their
neighbours on the roll landed in the same one.

Add `cadastre/notices.py` exposing:

    def revaluation_notices(roll) -> list[str]

Return one string per parcel, in the roll's own parcel order:

    "{pid} | {address} | band {label} | peers {n}"

* `label` is the parcel's valuation band under the roll's zoning schedule.
* `n` counts the *other* parcels on the roll carrying that same band, so a band with
  a single member reads `peers 0`.

Produce a notice for every parcel on the roll, including parcels in bands nobody else
shares. The roll's existing reports must keep working unchanged.
