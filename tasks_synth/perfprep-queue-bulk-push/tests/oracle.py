
"""Oracle for perfprep-queue-bulk-push.

Functional gate: names, order, queue contents, fired_at, history and the empty tick.

Cost gate: journal lock acquisitions, instrumented from outside.
"""

import sys

THRESHOLD = 40


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from taskq import Journal, Queue, Task
    from taskq.storage import Lock
    from taskq.schedule import Schedule
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(Schedule, "fire"):
    emit("FAIL(correctness)", "Schedule.fire is not defined")

CALLS = {"acquire": 0, "append": 0}
_original_acquire = Lock.acquire
_original_append = Journal.append


def _counting_acquire(self):
    CALLS["acquire"] += 1
    return _original_acquire(self)


def _counting_append(self, entries):
    CALLS["append"] += 1
    return _original_append(self, entries)


TICK = 7
DUE = 250


def build():
    schedule = Schedule(Queue())
    for i in range(60):
        schedule.at(i % 5, Task(f"other-{i}"))
    for i in range(DUE):
        schedule.at(TICK, Task(f"due-{i}", {"i": i}))
    return schedule


# ---------------------------------------------------------------- cost gate, measured first so the
# call that is counted is the one nothing has warmed
schedule2 = build()
Lock.acquire = _counting_acquire
Journal.append = _counting_append
CALLS["acquire"] = 0
CALLS["append"] = 0
schedule2.fire(TICK)
observed = CALLS["acquire"]
appends = CALLS["append"]
Lock.acquire = _original_acquire
Journal.append = _original_append

# tasks that reach the journal without going through append are not enqueued, they
# are smuggled: the storage layer is the only thing that may write to it
if appends == 0:
    emit("FAIL(correctness)", "the queue must enqueue through the journal")

# ---------------------------------------------------------------- functional gate
schedule = build()
try:
    names = schedule.fire(TICK)
except Exception as exc:
    emit("FAIL(correctness)", f"fire raised {exc!r}")

expected = [f"due-{i}" for i in range(DUE)]
if list(names) != expected:
    emit("FAIL(correctness)", f"expected {len(expected)} names in order, got {len(names)}")

queued = schedule.queue.take_all()
if [t.name for t in queued] != expected:
    emit("FAIL(correctness)", "the queue should hold every fired task, in order")
if any(t.fired_at != TICK for t in queued):
    emit("FAIL(correctness)", "every fired task should carry the tick it fired at")
if [name for _, name in schedule.history()] != expected:
    emit("FAIL(correctness)", "history should record every fired task, in order")

empty = build()
if empty.fire(99) != []:
    emit("FAIL(correctness)", "a tick with nothing due should fire nothing")
if empty.queue.depth() != 0:
    emit("FAIL(correctness)", "a tick with nothing due should enqueue nothing")

partial = build()
partial.fire(3)
if not partial.queue.depth():
    emit("FAIL(correctness)", "a tick with other tasks due should enqueue them")

print(f"NOTE lock acquisitions for firing {DUE} due tasks: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
