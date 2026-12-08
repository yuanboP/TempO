# Keep the first charge of each seal

Add `first_seals(charges)` to `gasworks/yard.py`.

A wagon train of retort charges arrives at the yard desk. The desk
keeps the first charge of each distinct seal and sends every later
charge that shares that seal back to the siding.

Return a new list of the kept charges, in the order they first
appeared on the train. Two charges share a seal when `seals_agree`
reports that they do.

An empty train yields an empty list. Do not modify the incoming list.
