# lockbook

A chamber passage book for a river lock.

Vessels are recorded as they clear a lock. Each passage carries the pool it
is bound for, a flag, draught, waiting time, and cargo. Call `ChamberLog.muster`
to lay passages into pool slots, then reduce with `total`, `peak`, and `count`.

`ChamberLog.echo` paints a pool-wide figure back onto every member of that pool.
Reports in `lockbook.reports` cover the usual end-of-watch summaries.
