## Rotation orders for a whole batch of requests

The yard book already tells us where a frame sits today. What it will not do is take
a season's worth of rotation requests and say what the beekeeper should actually
carry out at the hive.

Add `plan_rotation(hive, requests)` to `apiary/rotation.py`.

`requests` is a sequence of `RotationRequest(tag, target_position, reason)`. Walk it
in the given order and produce one `MoveOrder` per request, in that same order.
Tags on a rotation sheet are written by hand, so they must resolve the same way any
other written tag in the yard book resolves.

For each request:

* If no mounted frame answers to the request's tag, the order gets
  `status="missing"`, with `from_position` and `comb_age` both `None`.
* Otherwise, if some earlier request in the same sequence already claimed the same
  `target_position`, the order gets `status="contested"`.
* Otherwise, if the frame is already sitting in `target_position`, the order gets
  `status="settled"` and that position is now claimed.
* Otherwise the order gets `status="move"` and that position is now claimed.

A request whose tag is missing, or whose order is contested, does not claim its
target position. Orders that resolved to a frame carry that frame's current slot in
`from_position` and its comb age in `comb_age`; `target_position` and `reason` are
copied from the request, and `tag` is the tag exactly as it was written on the
request.

Return a `RotationPlan` whose `orders` is the list of orders, `moved` is the number
of orders with status `"move"`, and `untouched` is the number with status
`"settled"`.

```python
hive = Hive("OUT-3", [Frame("BX-0001", 0), Frame("BX-0002", 1), Frame("BX-0003", 2)])
plan = plan_rotation(hive, [
    RotationRequest("BX-0003", 0, "retire"),
    RotationRequest("bx 0002", 1, "hold"),
    RotationRequest("BX-4242", 3, "swap"),
    RotationRequest("BX-0001", 0, "shuffle"),
])
[o.status for o in plan.orders]   # ['move', 'settled', 'missing', 'contested']
plan.moved, plan.untouched        # (1, 1)
```
