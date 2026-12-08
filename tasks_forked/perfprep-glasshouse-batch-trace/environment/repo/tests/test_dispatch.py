import unittest

from glasshouse.dispatch import dispatch, dispatch_all, first_action
from glasshouse.presets import house_book
from glasshouse.readings import Reading, from_rows


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.book = house_book()

    def test_all_selecting_rules_fire(self):
        reading = Reading("r1", "3", ["BAY.3", "warm"])
        self.assertEqual(
            [action.rule_id for action in dispatch(self.book, reading)],
            ["vent-warm", "log-everything"],
        )

    def test_negated_term_suppresses(self):
        reading = Reading("r2", "3", ["bay.3", "warm", "vented"])
        self.assertEqual(
            [action.rule_id for action in dispatch(self.book, reading)],
            ["log-everything"],
        )

    def test_first_action_takes_earliest_rule(self):
        reading = Reading("r3", "1", ["bay.1", "dry", "bright"])
        self.assertEqual(first_action(self.book, reading).rule_id, "mist-dry")

    def test_first_action_may_be_none(self):
        reading = Reading("r4", "-", ["greenhouse"])
        self.assertIsNone(first_action(self.book, reading))

    def test_dispatch_all_concatenates(self):
        readings = from_rows(
            [
                ("r5", "1", "bay.1|dry", 21.0, 30.0),
                ("r6", "2", "bay.2|bright", 24.0, 55.0),
            ]
        )
        actions = dispatch_all(self.book, readings)
        self.assertEqual(
            [(a.reading_id, a.rule_id) for a in actions],
            [
                ("r5", "mist-dry"),
                ("r5", "log-everything"),
                ("r6", "shade-bright"),
                ("r6", "log-everything"),
            ],
        )


if __name__ == "__main__":
    unittest.main()
