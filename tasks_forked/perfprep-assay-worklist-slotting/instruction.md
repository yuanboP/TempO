## Lay the accepted samples out as instrument runs

`assaylab.worklist` can already say which samples share an instrument and a
priority band. The scheduling screen now wants the next step: the actual runs
an operator will start, cut to what each instrument can hold at once.

Add `plan_worklist(bench, samples)` to `assaylab/worklist.py`, together with a
frozen dataclass `WorklistEntry` in the same module whose fields are, in this
order: `instrument`, `slot`, `sample_ids`, `dwell_ms`.

`plan_worklist` returns a list of `WorklistEntry`:

* Samples are taken in bucket order: instruments in the order they are first
  seen in `samples`, and inside an instrument the higher priority band first.
  Inside a band, samples are in `sample_id` order.
* Each band is cut into consecutive runs holding at most `channels` samples,
  where `channels` is how many samples that instrument holds at once. A band
  never shares a run with another band, even when there is room left over.
* `sample_ids` is a tuple of the ids in that run, in the order above.
* `slot` numbers the runs of one instrument from 1 upwards, counting across
  all of that instrument's bands in the order they are emitted.
* `dwell_ms` is the instrument's per-sample dwell multiplied by the number of
  samples in the run.
* `plan_worklist(bench, [])` returns `[]`.

Example: eleven samples on `UV-401` (8 channels) split into a priority-2 band
of nine and a priority-0 band of two give slots 1 (eight ids), 2 (one id) and
3 (two ids), with `dwell_ms` of 320, 40 and 80.
