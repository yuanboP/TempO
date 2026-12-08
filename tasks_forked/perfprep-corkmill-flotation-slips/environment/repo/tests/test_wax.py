from tests.support import MillCase
from corkmill.wax import wax_passes, wax_tray


class WaxTests(MillCase):
    def test_flor_takes_two_passes(self):
        self.assertEqual(wax_passes(self.shift, self.stopper("A1")), 2)

    def test_superior_takes_one_pass(self):
        s = self.stopper("C1", stand_id="catalonia-2")
        self.assertEqual(wax_passes(self.shift, s), 1)

    def test_tray(self):
        tray = [self.stopper("A1"), self.stopper("C1", stand_id="catalonia-2")]
        self.assertEqual(wax_tray(self.shift, tray), [2, 1])
