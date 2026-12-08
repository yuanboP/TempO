# vaultgrid

Placement rules for a long term seed vault.

A **policy** is an ordered set of rules. Each rule pairs an accession pattern
with a vault and a capacity. A **shelf plan** turns a policy into something that
can place accessions; `plan.assign(code)` returns a `Placement` or `None`.

```python
from vaultgrid import policy, shelves

doc = {"name": "svalbard-2029", "rules": [
    {"label": "barley-any", "pattern": "HOR-**",
     "vault": "V-DRY-2", "capacity": 200},
]}
plan = shelves.ShelfPlan.from_policy(policy.Policy.from_mapping(doc))
plan.assign("HOR-2013-MX-0007")
```

Run the tests with:

```
python3 -m unittest discover -s tests -t .
```
