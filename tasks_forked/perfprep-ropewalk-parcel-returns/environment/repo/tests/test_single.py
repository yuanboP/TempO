import unittest

from hawser.single import lay_one, parcel_one
from hawser.types import Yarn


class LayOneTests(unittest.TestCase):
    def test_ticket_mirrors_yarn(self):
        yarn = Yarn("s1", "manila", 220, wrap=None)
        ticket = lay_one(yarn, lay="cable")
        self.assertEqual(ticket.tag, "s1")
        self.assertEqual(ticket.fibre, "manila")
        self.assertEqual(ticket.lay, "cable")
        self.assertIsNone(ticket.wrap)

    def test_rejects_plain_string(self):
        with self.assertRaises(TypeError):
            lay_one("s2")


class ParcelOneTests(unittest.TestCase):
    def test_records_canvas_on_ticket(self):
        yarn = Yarn("s3", "hemp", 130)
        ticket = parcel_one(yarn, "no.4-tarred", lay="left")
        self.assertEqual(ticket.wrap, "no.4-tarred")
        self.assertEqual(ticket.lay, "left")
        self.assertEqual(ticket.tag, "s3")
        self.assertIsNone(yarn.wrap)

    def test_unknown_grade(self):
        with self.assertRaises(ValueError):
            parcel_one(Yarn("s4", "hemp", 100), "burlap")


if __name__ == "__main__":
    unittest.main()
