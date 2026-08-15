Add firing to the scheduler.

`Schedule` can already report which tasks are due at a tick and record that a task
fired. Add a method

    fire(tick)

which, for every task due at that tick, in registration order:

  * records that it fired at that tick, through `record`, and
  * enqueues it on the schedule's queue

and returns the list of task names it fired.

A tick with nothing due fires nothing and returns an empty list. Every fired task
must end up on the queue, in registration order, and must carry the tick it fired
at.

Keep the existing methods unchanged and the existing test suite passing.
