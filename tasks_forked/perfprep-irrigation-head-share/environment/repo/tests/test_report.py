import io
import unittest

import fixtures

from sluice import cli, plan, report


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.district = fixtures.small()
        self.turn = plan.build_plan(self.district, fixtures.orders())

    def test_header(self):
        self.assertEqual(
            report.render_header(self.district), "Poplar Ditch: 6 channels off HEAD"
        )

    def test_one_line_per_row(self):
        lines = report.render_sheet(self.district, self.turn)
        self.assertEqual(len(lines), len(self.turn.rows))
        for line, row in zip(lines, self.turn.rows):
            self.assertTrue(line.startswith("%s %d via " % (row.channel, row.volume)))
            self.assertIn(">".join(row.route), line)

    def test_shortfall(self):
        self.assertEqual(
            report.render_shortfall(self.district, self.turn), ["LAT-B1 short by 60"]
        )

    def test_cli_emits_every_row(self):
        buf = io.StringIO()
        cli.emit(self.district, fixtures.orders(), out=buf)
        self.assertEqual(len(buf.getvalue().strip().splitlines()), 6)


if __name__ == "__main__":
    unittest.main()
