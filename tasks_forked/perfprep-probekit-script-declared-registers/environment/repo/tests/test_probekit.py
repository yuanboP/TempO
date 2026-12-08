
import unittest

from probekit import Register, RegisterSet, UnknownRegister
from probekit.reader import Target, read, read_window
from probekit.script import find, offset_of, writable


def regs():
    return RegisterSet([
        Register("ctrl", 0x00),
        Register("status", 0x04, writable=False),
        Register("data", 0x08),
    ])


class TestRegisterSet(unittest.TestCase):
    def test_named(self):
        self.assertEqual(regs().named("data").offset, 0x08)

    def test_unknown(self):
        with self.assertRaises(UnknownRegister):
            regs().named("nope")

    def test_names_in_declaration_order(self):
        self.assertEqual(regs().names(), ["ctrl", "status", "data"])


class TestReader(unittest.TestCase):
    def test_read(self):
        t = Target({0x08: 42})
        self.assertEqual(read(regs(), t, "data"), 42)

    def test_read_window(self):
        t = Target({0x00: 1, 0x04: 2})
        self.assertEqual(read_window(regs(), t, ["ctrl", "status"]), {"ctrl": 1, "status": 2})

    def test_read_window_skips_undeclared(self):
        self.assertEqual(read_window(regs(), Target(), ["ghost"]), {})


class TestScript(unittest.TestCase):
    def test_find(self):
        self.assertEqual(find(regs(), "ctrl").offset, 0x00)

    def test_offset_of(self):
        self.assertEqual(offset_of(regs(), "status"), 0x04)

    def test_writable(self):
        self.assertTrue(writable(regs(), "ctrl"))
        self.assertFalse(writable(regs(), "status"))

    def test_find_unknown(self):
        with self.assertRaises(UnknownRegister):
            find(regs(), "ghost")


if __name__ == "__main__":
    unittest.main()
