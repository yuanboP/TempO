# foundry

Pour-floor control for a small investment-casting shop.

```python
from foundry import Foundry

shop = Foundry("C7")
castings = shop.pour_run("GX40", ["M-101", "M-102", "M-103"])
```

Run the tests with:

```
python3 -m unittest discover -s tests -t . -q
```
