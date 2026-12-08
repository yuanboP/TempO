# Collapse weigh-bridge tickets

The yard clerk files a ticket for every bolt that comes off the bed.
Several tickets can later prove to share one flex reading at the brake.

Add a function `collapse_tickets(tickets)` in `osiery/tickets.py`.

Given a list of `Withy` objects, return a new list holding the first
withy of each distinct flex reading, in the order those readings first
appear.

Two withies share a flex reading exactly when `same_flex` is true.

Keep the original objects; do not build replacements. An empty list
returns an empty list. A list whose withies all share one reading
returns a single-element list (the first withy).
