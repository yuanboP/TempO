from tests.support import MillCase
from corkmill.slips import lot_tag


class ExistingSlipTests(MillCase):
    def test_lot_tag_joins_stand_and_mark(self):
        s = self.stopper("A1", stand_id="alentejo-4")
        self.assertEqual(lot_tag(s), "alentejo-4:A1")
