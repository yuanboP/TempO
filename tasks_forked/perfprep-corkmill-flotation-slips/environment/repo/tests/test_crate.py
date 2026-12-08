from tests.support import MillCase
from corkmill.crate import crate_label, crate_mix


class CrateTests(MillCase):
    def test_mix_counts_grades_from_the_shift_book(self):
        tray = [
            self.stopper("A1"),
            self.stopper("A2"),
            self.stopper("C1", stand_id="catalonia-2"),
        ]
        self.assertEqual(crate_mix(self.shift, tray), {"flor": 2, "superior": 1})

    def test_label_is_stable(self):
        tray = [
            self.stopper("C1", stand_id="catalonia-2"),
            self.stopper("A1"),
        ]
        self.assertEqual(crate_label(self.shift, tray), "crate[flor:1,superior:1]")

    def test_empty_crate(self):
        self.assertEqual(crate_mix(self.shift, []), {})
        self.assertEqual(crate_label(self.shift, []), "crate[]")
