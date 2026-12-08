# kilnplan

Firing programs for electric kilns.

```python
from kilnplan.fixtures import stock_profile, stock_program
from kilnplan import build_schedule, summarize

profile = stock_profile()
program = stock_program(24)
for row in summarize(build_schedule(profile, program), profile):
    print(row["label"], row["peak_c"])
```

Run the tests with `python3 -m unittest discover -s tests -t .`.
