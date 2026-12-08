import unittest

from limeworks.errors import TicketSyntax
from limeworks.parse import parse_ticket


class ParseTicketTests(unittest.TestCase):
    def test_reads_fields_and_ignores_comments(self) -> None:
        spec = parse_ticket(
            "# yard note\n"
            "stone: Chalk\n"
            "layers: 4\n"
            "eye: 2\n"
            "damper: half\n"
            "poke: 3\n"
            "finish: quick\n"
        )
        self.assertEqual(spec.stone, "chalk")
        self.assertEqual(spec.layers, 4)
        self.assertEqual(spec.eyes, 2)
        self.assertEqual(spec.damper, "half")
        self.assertEqual(spec.poke, 3)
        self.assertEqual(spec.finish, "quick")

    def test_defaults_when_optional_fields_omitted(self) -> None:
        spec = parse_ticket("stone: limestone\nlayers: 2\n")
        self.assertEqual(spec.eyes, 1)
        self.assertEqual(spec.damper, "half")
        self.assertEqual(spec.poke, 2)
        self.assertEqual(spec.finish, "quick")

    def test_blank_source_leaves_stone_unset(self) -> None:
        spec = parse_ticket("\n# nothing\n")
        self.assertIsNone(spec.stone)
        self.assertEqual(spec.layers, 0)

    def test_rejects_unknown_key(self) -> None:
        with self.assertRaises(TicketSyntax):
            parse_ticket("stone: chalk\nfluke: 1\n")

    def test_rejects_line_without_colon(self) -> None:
        with self.assertRaises(TicketSyntax):
            parse_ticket("just a note")

    def test_rejects_bad_damper(self) -> None:
        with self.assertRaises(TicketSyntax):
            parse_ticket("stone: chalk\nlayers: 1\ndamper: cracked\n")


if __name__ == "__main__":
    unittest.main()
