import unittest

from greenhouse.windows import ServiceCalendar, service_window_for, render_window


class WindowTest(unittest.TestCase):
    def test_plain_due_day(self):
        cal = ServiceCalendar(grace_days=7)
        row = {"last_service_day": 180, "service_interval": 21}
        self.assertEqual(service_window_for(row, cal), (201, 208))

    def test_blackout_pushes_forward(self):
        cal = ServiceCalendar(blackout_days=(201, 202), grace_days=5)
        row = {"last_service_day": 180, "service_interval": 21}
        self.assertEqual(service_window_for(row, cal), (203, 208))

    def test_render(self):
        self.assertEqual(render_window((11, 18)), "11-18")


if __name__ == "__main__":
    unittest.main()
