import unittest

from ropewalk.catalog import mill_table
from ropewalk.jack import press_card
from ropewalk.strands import form_coil, read_lay, ticket_note
from ropewalk.yarns import Yarn


class StrandTests(unittest.TestCase):
    def test_ticket_note_wording(self):
        table = mill_table()
        card = press_card(table)
        yarn = Yarn("cotton", 200, "S")
        spec = read_lay(yarn, card)
        note = ticket_note(yarn, spec)
        self.assertEqual(
            note,
            "cotton 200tex S laid 3x @ 42.0/m pitch 12.0mm beeswax",
        )

    def test_form_coil_mass_from_tex(self):
        yarns = [Yarn("hemp", 1000, "S"), Yarn("hemp", 2000, "Z")]
        table = mill_table()
        card = press_card(table)
        specs = [read_lay(y, card) for y in yarns]
        coil = form_coil(yarns, specs, 100, purpose="sheet")
        self.assertAlmostEqual(coil.mass_g, 300.0)

    def test_form_coil_rejects_length_mismatch(self):
        yarns = [Yarn("hemp", 400, "S")]
        with self.assertRaises(ValueError):
            form_coil(yarns, [], 10, purpose="sheet")

    def test_form_coil_rejects_non_positive_length(self):
        yarns = [Yarn("hemp", 400, "S")]
        table = mill_table()
        card = press_card(table)
        specs = [read_lay(yarns[0], card)]
        with self.assertRaises(ValueError):
            form_coil(yarns, specs, 0, purpose="sheet")


if __name__ == "__main__":
    unittest.main()
