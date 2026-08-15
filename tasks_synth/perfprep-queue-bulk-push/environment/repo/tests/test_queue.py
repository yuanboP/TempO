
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
