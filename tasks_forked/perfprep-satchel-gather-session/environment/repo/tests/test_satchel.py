
import unittest

from satchel import Courier, Transport, Unavailable
from satchel.labels import label, label_one, missing, pull
from satchel.manifest import build, weights


def courier():
    t = Transport({
        "p1": {"depot": "north", "weight": 400},
        "p2": {"depot": "south", "weight": 900},
        "p3": {"depot": "north", "weight": 120},
    })
    return Courier(t)


class TestCourier(unittest.TestCase):
    def test_fetch(self):
        self.assertEqual(courier().fetch("p1")["depot"], "north")

    def test_unavailable(self):
        with self.assertRaises(Unavailable):
            courier().fetch("nope")

    def test_holds(self):
        self.assertTrue(courier().holds("p2"))
        self.assertFalse(courier().holds("p9"))


class TestManifest(unittest.TestCase):
    def test_build(self):
        c = courier()
        found = build(c, ["p1", "p3"])
        self.assertEqual(sorted(found), ["p1", "p3"])

    def test_build_is_one_dispatch(self):
        c = courier()
        build(c, ["p1", "p2", "p3"])
        self.assertEqual(len(c.transport.log), 1)

    def test_weights(self):
        self.assertEqual(weights(courier(), ["p3"]), {"p3": 120})

    def test_build_empty(self):
        c = courier()
        self.assertEqual(build(c, []), {})


class TestLabels(unittest.TestCase):
    def test_pull(self):
        self.assertEqual(pull(courier(), "p2")["weight"], 900)

    def test_label(self):
        self.assertEqual(label("p1", {"depot": "north", "weight": 400}),
                         "p1 -> north (400g)")

    def test_label_one(self):
        self.assertEqual(label_one(courier(), "p1"), "p1 -> north (400g)")

    def test_missing(self):
        self.assertEqual(missing(courier(), ["p1", "p9"]), ["p9"])


if __name__ == "__main__":
    unittest.main()
