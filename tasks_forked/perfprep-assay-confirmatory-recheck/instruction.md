## Confirmatory recheck report

Benches re-read a sample at a confirmatory dilution when the first read is
questioned. The dilution depends on the sample's matrix, so two samples in the
same run can be re-read differently. Reviewers currently work this out by hand.

Add `recheck_report(samples, bench_id)` to `assaylab/reports.py`.

For every sample in `samples`, in the order given, compare the bands the sample
lands in on a plain read (dilution `1.0`) with the bands it lands in on a
confirmatory read at `matrix.confirm_factor(sample["matrix"])`. Report the
analytes whose band is not the same in both reads.

Return a list with one entry per sample:

```python
{
    "sample_id": "S001",
    "confirm_factor": 2.0,
    "shifts": [
        {"analyte": "alt", "band": "normal", "confirm_band": "high"},
    ],
}
```

- `confirm_factor` is the matrix's confirmatory dilution.
- `shifts` lists only the analytes whose band differs between the two reads,
  sorted by analyte name. `band` is from the plain read, `confirm_band` from
  the confirmatory read.
- A sample with no differing analyte still gets an entry, with `shifts` set to
  an empty list.
- Analytes the bench holds no curve for are not graded and never appear.

Grading rules, band placement and matrix handling are unchanged; the new report
must agree with the existing ones about what band a read lands in.
