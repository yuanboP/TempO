## Blend certificate

Intake blends several lots together and wants one sheet that covers a lot on
every profile they care about, rather than one digest per profile.

Add to `granary/reports.py`:

```python
@dataclass(frozen=True)
class CertificateRow:
    sample_id: str
    profile: str
    value: float
    within_tolerance: bool


@dataclass(frozen=True)
class BlendCertificate:
    lot_id: str
    rows: tuple
    spread: dict
    rejected: tuple


def blend_certificate(lot, profile_names):
    ...
```

Behaviour of `blend_certificate(lot, profile_names)`:

* `lot_id` is the lot's id.
* `rows` is a tuple of `CertificateRow`, grouped by profile in the order the
  caller gave the profile names, and within a profile in the lot's draw order.
* `value` is the same reading the existing panels report for that sample on
  that profile.
* `within_tolerance` is `True` when the reading sits inside the profile's
  grading band (target +/- tolerance), matching what the rest of the package
  treats as in band.
* `spread` maps every requested profile name to `round(high - low, 4)` over
  that profile's readings for the lot; `0.0` when the lot has no samples.
* `rejected` is a tuple of the sample ids that are out of band on at least one
  of the requested profiles, sorted ascending, each id appearing once.
* A profile name the bench room does not stock raises `UnknownProfile`, and it
  does so even when the lot has no samples.

Also add `certificate_lines(certificate)` returning a list of text lines:

* first line `"blend %s" % certificate.lot_id`
* then, for each requested profile in order, one line
  `"  %-9s spread=%s rejected=%d" % (profile_name, spread, n)` where `n` counts
  that profile's rows with `within_tolerance` False.

Do not change the existing public behaviour of the package; the current tests
must keep passing.
