from tests.support import MillCase
from corkmill.punch import crown_depth, punch_tray


class PunchTests(MillCase):
    def test_tight_grain_wide_cork(self):
        s = self.stopper("A1", diameter_mm=24)
        self.assertEqual(crown_depth(self.shift, s), 4)

    def test_tight_grain_narrow_cork(self):
        s = self.stopper("A2", diameter_mm=21)
        self.assertEqual(crown_depth(self.shift, s), 3)

    def test_open_grain_wide_cork(self):
        s = self.stopper("C1", stand_id="catalonia-2", diameter_mm=24)
        self.assertEqual(crown_depth(self.shift, s), 6)

    def test_tray_matches_single_calls(self):
        tray = [
            self.stopper("A1", diameter_mm=21),
            self.stopper("C1", stand_id="catalonia-2", diameter_mm=24),
        ]
        self.assertEqual(punch_tray(self.shift, tray), [3, 6])
