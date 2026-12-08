from tests.support import MillCase
from corkmill.grade import grade_stopper, grade_tray


class GradeTests(MillCase):
    def test_accepts_dry_floating_flor(self):
        s = self.stopper("A1", buoyancy=0.90, moisture=5.0)
        self.assertEqual(grade_stopper(self.shift, s), "flor")

    def test_rejects_wet_cork(self):
        s = self.stopper("A2", moisture=7.1)
        self.assertEqual(grade_stopper(self.shift, s), "reject-wet")

    def test_rejects_sinker(self):
        s = self.stopper("A3", buoyancy=0.70)
        self.assertEqual(grade_stopper(self.shift, s), "reject-sink")

    def test_other_stand_uses_its_own_grade(self):
        s = self.stopper("C1", stand_id="catalonia-2", buoyancy=0.80, moisture=7.0)
        self.assertEqual(grade_stopper(self.shift, s), "superior")

    def test_tray_preserves_order(self):
        tray = [
            self.stopper("A1"),
            self.stopper("A2", moisture=9.0),
            self.stopper("C1", stand_id="catalonia-2"),
        ]
        self.assertEqual(grade_tray(self.shift, tray), ["flor", "reject-wet", "superior"])
