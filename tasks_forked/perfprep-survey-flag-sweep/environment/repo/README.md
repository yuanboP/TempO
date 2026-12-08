# codebook

Survey codebooks in Python: a small condition language plus the machinery that
uses it — skip logic, scale populations, edit rules and wave-level audits.

```python
from codebook import Rule, Step, load_rules, route_wave

flow = [Step("Q10", "age < 18"), Step("Q20", "employed == 1"), Step("Q99")]
route_wave(records, flow)
```

Conditions compare record fields against literals and combine with
`and` / `or` / `not`, `in [...]` and `missing(field)`.

Run the tests with:

```
python3 -m unittest discover -s tests -t .
```
