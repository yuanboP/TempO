## Melt sheet

The pouring floor wants one printed sheet per melt order.

Add `PlanSession.melt_sheet(order)`. It returns a `list` of `str`, one string
per line item of the order, in the order the line items appear. A grade that
turns up on several line items is printed for each of them.

Each string is the grade's house line followed by a space, the character `x`,
and the line item's batch count.

For the order

```python
order = load_order({
    "ref": "M-8801",
    "vendor": "northforge",
    "items": [{"code": "NF-118", "batches": 2},
              {"code": "NF-310", "batches": 4}],
})
```

`PlanSession("Ellis Road").melt_sheet(order)` returns

```python
['NF-118 Northforge Grey 118 - liquidus 1218C - iron x2',
 'NF-310 Northforge Silumin 310 - liquidus 611C - light x4']
```

An unknown grade code must still raise `UnknownGrade`, and an unknown vendor
must still raise `UnknownVendor`.
