
import unittest

from kvclient import Client, Missing, Transport
from kvclient.records import Record, referenced_ids, warm
from kvclient.render import header, line, rendered, titles


def build():
    transport = Transport({
        "user:1": {"name": "ada"},
        "user:2": {"name": "grace"},
        "doc:1": {"title": "first"},
    })
    return Client(transport)


class TestClient(unittest.TestCase):
    def test_get(self):
        self.assertEqual(build().get("user:1")["name"], "ada")

    def test_missing(self):
        with self.assertRaises(Missing):
            build().get("nope")

    def test_default(self):
        self.assertIsNone(build().get("nope", None))

    def test_exists(self):
        self.assertTrue(build().exists("doc:1"))
        self.assertFalse(build().exists("doc:9"))


class TestRecords(unittest.TestCase):
    def test_referenced_ids(self):
        records = [Record("a", refs=("user:1",)), Record("b", refs=("user:1", "user:2"))]
        self.assertEqual(referenced_ids(records), ["user:1", "user:2"])

    def test_warm(self):
        records = [Record("a", refs=("user:1",))]
        self.assertEqual(sorted(warm(build(), records)), ["user:1"])


class TestRender(unittest.TestCase):
    def test_line(self):
        self.assertEqual(line(Record("a", {"title": "T"}), {"name": "ada"}), "a: T [ada]")

    def test_rendered(self):
        client = build()
        self.assertEqual(rendered(client, Record("a", {"title": "T"}, ("user:1",))),
                         "a: T [ada]")
        self.assertEqual(rendered(client, Record("b", {"title": "U"})), "b: U [?]")

    def test_header_and_titles(self):
        records = [Record("a", {"title": "T"})]
        self.assertEqual(header(records), "1 records")
        self.assertEqual(titles(records), ["T"])


if __name__ == "__main__":
    unittest.main()
