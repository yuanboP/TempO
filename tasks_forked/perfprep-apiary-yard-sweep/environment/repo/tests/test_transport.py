import unittest

from apiary.transport import Courier, post_manifest, seal_row


class TestTransport(unittest.TestCase):
    def test_seal_is_stable(self):
        row = {"form": "sweep", "hive": "H-01"}
        self.assertEqual(seal_row(row), seal_row(dict(row)))
        self.assertTrue(seal_row(row).startswith("LDG-"))

    def test_post_manifest_answers_in_order(self):
        rows = [{"hive": "H-01"}, {"hive": "H-02"}]
        stamps = post_manifest("bond://x", rows)
        self.assertEqual(stamps, [seal_row(rows[0]), seal_row(rows[1])])

    def test_courier_logs_manifest_sizes(self):
        courier = Courier()
        courier.deliver_manifest([{"hive": "H-01"}, {"hive": "H-02"}])
        courier.deliver_one({"hive": "H-03"})
        self.assertEqual(courier.manifests, [2, 1])
        self.assertEqual(courier.rows_lodged(), 3)

    def test_deliver_one_returns_a_bare_stamp(self):
        courier = Courier()
        row = {"hive": "H-09"}
        self.assertEqual(courier.deliver_one(row), seal_row(row))


if __name__ == "__main__":
    unittest.main()
