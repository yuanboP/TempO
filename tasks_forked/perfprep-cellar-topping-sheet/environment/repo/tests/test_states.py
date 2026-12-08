import unittest

from barrelhouse.states import DUE, STEADY, URGENT, WATCH, classify
from tests.fixtures import DAY, build_registry


class ClassifyTest(unittest.TestCase):
    def setUp(self):
        self.manifest = build_registry().manifest()

    def state(self, code):
        return classify(self.manifest.record(code), DAY)

    def test_steady(self):
        self.assertEqual(self.state("A-01"), STEADY)

    def test_watch_on_ullage(self):
        self.assertEqual(self.state("A-02"), WATCH)

    def test_due_on_ullage(self):
        self.assertEqual(self.state("A-03"), DUE)

    def test_urgent_on_ullage(self):
        self.assertEqual(self.state("B-01"), URGENT)

    def test_idle_days_promote(self):
        record = self.manifest.record("B-03")
        self.assertEqual(classify(record, DAY), WATCH)
        self.assertEqual(classify(record, 150), DUE)
        self.assertEqual(classify(record, 180), URGENT)


if __name__ == "__main__":
    unittest.main()
