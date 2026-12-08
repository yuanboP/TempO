## Flag samples that fall under their stratum's cutoff

Each stratum in a program has a grade cutoff agreed with the client. We want the
screening module to report the samples that came back under it.

Add `flag_below_cutoff(sample_set, cutoffs)` to `coreflow/screening.py`.

- `cutoffs` maps a stratum label to the minimum acceptable grade for that stratum.
- Return one `Finding` for every sample whose grade is strictly below the cutoff
  of the stratum its depth falls in.
- `Finding.stratum` is that stratum's label, `Finding.grade` is the sample's own
  grade, and `Finding.shortfall` is `round(cutoff - sample.grade, 6)`.
- A sample whose stratum has no entry in `cutoffs` produces no finding.
- Findings come back in the order the samples appear in `sample_set.samples`.
- An empty `cutoffs` returns an empty list.
