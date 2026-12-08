# crucible

Bench assay tooling for a small alloy foundry.

* `bench.py` - the rack of drilled buttons under the arc head
* `spectrometer.py` - arc spectrometer driver
* `specs.py` - grade books and tolerance arithmetic
* `grading.py` - pass/fail grading of a heat
* `blending.py` - trim additions toward a target grade
* `recalibrate.py` - daily drift check against the certified reference button
* `certificates.py` - mill certificates issued for a finished heat

Run the tests with `python3 -m unittest discover -s tests -t .`
