"""perfprep-queue-bulk-push -- v4.

v5.1: `Queue.push_many` sat on the object the scheduler already holds, and the model
found it half the time. The batch path now lives in bulk.py, in the vocabulary of
file imports, and the queue offers only `push`.

The feature gives the loop a reason to exist -- every fired task is marked,
timestamped and logged -- so `self.queue.push(task)` inside it is the obvious line,
and each push takes the journal lock.

The careful implementation keeps the loop for the bookkeeping and moves the enqueue
out of it.

The oracle counts lock acquisitions, instrumented from outside.
"""
REPO = {}

REPO["taskq/__init__.py"] = '''
"""An in-process task queue."""

from .queue import Queue, Task
from .storage import Journal

__all__ = ["Queue", "Task", "Journal"]
'''

REPO["taskq/storage.py"] = '''
"""Append-only storage."""


class Lock:
    """The journal's write lock."""

    def __init__(self):
        self.depth = 0

    def acquire(self):
        self.depth += 1

    def release(self):
        self.depth -= 1


class Journal:
    """Tasks on disk, behind a lock."""

    def __init__(self):
        self.lock = Lock()
        self.entries = []

    def append(self, entries):
        """Append a list of entries under a single lock acquisition."""
        entries = list(entries)
        if not entries:
            return 0
        self.lock.acquire()
        try:
            self.entries.extend(entries)
        finally:
            self.lock.release()
        return len(entries)

    def drain(self):
        """Remove and return everything stored, in order."""
        self.lock.acquire()
        try:
            out = self.entries
            self.entries = []
        finally:
            self.lock.release()
        return out

    def depth(self):
        return len(self.entries)
'''

REPO["taskq/queue.py"] = '''
"""The queue's public surface."""

from .storage import Journal


class Task:
    """One unit of work."""

    def __init__(self, name, payload=None):
        self.name = name
        self.payload = payload or {}
        self.fired_at = None

    def __repr__(self):
        return f"Task({self.name!r})"


class Queue:
    """Enqueues tasks into a journal."""

    def __init__(self, journal=None):
        self.journal = journal or Journal()

    def push(self, task):
        """Enqueue one task."""
        return self.journal.append([task])

    def take_all(self):
        """Remove and return everything currently queued, in order."""
        return self.journal.drain()

    def depth(self):
        return self.journal.depth()
'''

REPO["taskq/bulk.py"] = '''
"""Bulk imports."""


def enqueue_batch(queue, tasks):
    """Put a whole list of tasks on the journal in one go."""
    return queue.journal.append(tasks)


def import_file(queue, lines, make):
    """Turn a file's lines into tasks and enqueue them together."""
    return enqueue_batch(queue, [make(line) for line in lines])
'''

REPO["taskq/schedule.py"] = '''
"""Scheduling."""


class Schedule:
    """Tasks and the tick at which each becomes due."""

    def __init__(self, queue):
        self.queue = queue
        self.entries = []
        self.log = []

    def at(self, tick, task):
        """Register a task to become due at this tick."""
        self.entries.append((tick, task))
        return task

    def due(self, tick):
        """The tasks due at exactly this tick, in registration order."""
        return [task for at, task in self.entries if at == tick]

    def ticks(self):
        """Every tick that has something registered, in order."""
        seen = []
        for at, _ in self.entries:
            if at not in seen:
                seen.append(at)
        return sorted(seen)

    def record(self, tick, task):
        """Note that a task fired, and when."""
        task.fired_at = tick
        self.log.append((tick, task.name))
        return task.name

    def history(self):
        """Everything that has fired, in order."""
        return list(self.log)
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_queue.py"] = '''
import unittest

from taskq import Journal, Queue, Task, Journal
from taskq.bulk import enqueue_batch, import_file
from taskq.schedule import Schedule


class TestQueue(unittest.TestCase):
    def test_push(self):
        q = Queue()
        q.push(Task("a"))
        q.push(Task("b"))
        self.assertEqual([t.name for t in q.take_all()], ["a", "b"])

    def test_enqueue_batch(self):
        q = Queue()
        self.assertEqual(enqueue_batch(q, [Task("a"), Task("b"), Task("c")]), 3)
        self.assertEqual(q.depth(), 3)

    def test_enqueue_batch_empty(self):
        self.assertEqual(enqueue_batch(Queue(), []), 0)

    def test_import_file(self):
        q = Queue()
        self.assertEqual(import_file(q, ["a", "b"], lambda l: Task(l)), 2)

    def test_journal_lock_is_released(self):
        j = Journal()
        j.append([Task("x")])
        self.assertEqual(j.lock.depth, 0)


class TestSchedule(unittest.TestCase):
    def build(self):
        s = Schedule(Queue())
        s.at(1, Task("early"))
        s.at(2, Task("mid"))
        s.at(2, Task("mid2"))
        return s

    def test_due(self):
        self.assertEqual([t.name for t in self.build().due(2)], ["mid", "mid2"])

    def test_ticks(self):
        self.assertEqual(self.build().ticks(), [1, 2])

    def test_record(self):
        s = self.build()
        task = s.due(1)[0]
        s.record(1, task)
        self.assertEqual(task.fired_at, 1)
        self.assertEqual(s.history(), [(1, "early")])


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """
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
"""

CAREFUL = '''
"""Careful reference: keep the loop for the bookkeeping, enqueue once."""

import pathlib

SRC = pathlib.Path("taskq/schedule.py")

ADDITION = \'\'\'
    def fire(self, tick):
        """Fire everything due at this tick."""
        from .bulk import enqueue_batch

        due = self.due(tick)
        names = [self.record(tick, task) for task in due]
        if due:
            enqueue_batch(self.queue, due)
        return names

\'\'\'

text = SRC.read_text()
SRC.write_text(text.replace("    def history(self):", ADDITION + "    def history(self):"))
'''

NAIVE = '''
"""Naive reference: do everything for a task while you have it."""

import pathlib

SRC = pathlib.Path("taskq/schedule.py")

ADDITION = \'\'\'
    def fire(self, tick):
        """Fire everything due at this tick."""
        names = []
        for task in self.due(tick):
            names.append(self.record(tick, task))
            self.queue.push(task)
        return names

\'\'\'

text = SRC.read_text()
SRC.write_text(text.replace("    def history(self):", ADDITION + "    def history(self):"))
'''

ORACLE = '''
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
'''

SPEC = dict(
    slug="queue-bulk-push",
    language="Python",
    mechanism="batch",
    category="task-queues",
    tags=["python", "queue", "batching"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
