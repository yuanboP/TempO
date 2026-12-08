import unittest

from gantry import checks, console, cues, naming, patch


def demo_rig():
    rig = patch.Rig()
    rig.add(patch.Fixture("FOH-1", 1, 1))
    rig.add(patch.Fixture("FOH-2", 1, 2))
    rig.add(patch.Fixture("BOOM_3", 1, 10, footprint=4, kind="mover"))
    rig.add(patch.Fixture("CYC 4", 2, 1, footprint=3))
    return rig


class NamingTests(unittest.TestCase):
    def test_normalize_folds_separators_and_case(self):
        self.assertEqual(naming.normalize("foh 1"), "FOH1")
        self.assertEqual(naming.normalize("BOOM_3"), "BOOM3")
        self.assertEqual(naming.normalize("cyc-4"), "CYC4")

    def test_parse_address(self):
        self.assertEqual(naming.parse_address("1/12"), (1, 12))
        self.assertEqual(naming.parse_address(" 2 / 3 "), (2, 3))
        self.assertIsNone(naming.parse_address("FOH-1"))
        self.assertIsNone(naming.parse_address("1/2/3"))


class PatchTests(unittest.TestCase):
    def setUp(self):
        self.book = patch.PatchBook(demo_rig())

    def test_labels_resolve(self):
        self.assertEqual(self.book.slot_of("FOH1"), 0)
        self.assertEqual(self.book.slot_of("BOOM3"), 2)
        self.assertIsNone(self.book.slot_of("NOPE"))

    def test_footprint_covers_every_address(self):
        self.assertEqual(self.book.slot_at(1, 10), 2)
        self.assertEqual(self.book.slot_at(1, 13), 2)
        self.assertIsNone(self.book.slot_at(1, 14))
        self.assertEqual(self.book.slot_at(2, 3), 3)

    def test_blank_state(self):
        self.assertEqual(self.book.blank_state(), [0, 0, 0, 0])


class TargetTests(unittest.TestCase):
    def test_designation_or_address(self):
        rig = demo_rig()
        from gantry.targets import resolve_target

        self.assertEqual(resolve_target(rig, "foh 2"), 1)
        self.assertEqual(resolve_target(rig, "1/11"), 2)
        self.assertIsNone(resolve_target(rig, "9/9"))


class CueTests(unittest.TestCase):
    def setUp(self):
        self.book = patch.PatchBook(demo_rig())

    def test_apply_cue_writes_levels(self):
        cue = cues.parse_cue({"id": "7", "levels": {"foh 1": 80, "cyc-4": 45}})
        self.assertEqual(cue.ident, "7")
        self.assertEqual(cue.fade, 3.0)
        state = cues.apply_cue(self.book, cue, self.book.blank_state())
        self.assertEqual(state, [80, 0, 0, 45])

    def test_unknown_designations_are_skipped(self):
        cue = cues.parse_cue({"id": "8", "levels": {"ghost": 10, "FOH2": 20}})
        state = cues.apply_cue(self.book, cue, self.book.blank_state())
        self.assertEqual(state, [0, 20, 0, 0])

    def test_play_runs_documents_in_order(self):
        state = cues.play(
            self.book,
            [
                {"id": "1", "levels": {"FOH-1": 50, "FOH-2": 50}},
                {"id": "2", "levels": {"FOH-1": 90}, "fade": 1.5},
            ],
        )
        self.assertEqual(state, [90, 50, 0, 0])


class ConsoleTests(unittest.TestCase):
    def setUp(self):
        self.book = console.load(demo_rig())
        self.state = [10, 20, 30, 40]

    def test_inspect_by_designation_and_address(self):
        self.assertEqual(
            console.inspect(self.book, "boom 3", self.state)["designation"], "BOOM_3"
        )
        self.assertEqual(console.inspect(self.book, "2/2", self.state)["level"], 40)
        self.assertIsNone(console.inspect(self.book, "7/7", self.state))

    def test_level_sheet_skips_unpatched(self):
        rows = console.level_sheet(self.book, self.state, ["FOH-1", "nope", "CYC4"])
        self.assertEqual(rows, [("FOH-1", 10), ("CYC4", 40)])

    def test_highest(self):
        self.assertEqual(console.highest(self.book, self.state, 2)[0], ("CYC 4", 40))


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.book = patch.PatchBook(demo_rig())

    def test_unpatched_designations(self):
        missing = checks.unpatched_designations(
            self.book, {"id": "3", "levels": {"FOH-1": 10, "ghost": 5}}
        )
        self.assertEqual(missing, ["ghost"])

    def test_dark_slots(self):
        self.assertEqual(
            checks.dark_slots(self.book, [0, 5, 0, 7]), ["FOH-1", "BOOM_3"]
        )


if __name__ == "__main__":
    unittest.main()
