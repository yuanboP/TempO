"""perfprep-probekit-script-declared-registers -- forked from marshmallow's enum name map.

The real regression, upstream: an Enum builds a name-to-member map at class creation
and exposes it through `EnumType.__getitem__`, so `Color['RED']` is a dict read. Its
consumer is by-name indexing, the documented way to fetch a member. A later feature
searched the member list for a matching name instead, turning a keyed read into a
linear scan repeated per field.

What is kept: the contract. A declaration builds a lookup at definition time; the
documented way to reach a member goes through it; a feature that searches the member
sequence pays members x fields.

What is replaced: no enums, no serialisation library, no marshmallow. This is a
debug-probe package where a script declares registers. A `RegisterSet` builds its
name map when the set is declared, and the single-register reader is its consumer.

The trap at the edit site: `find(registers, name)` is already in the module being
edited and walks the declared order -- correctly, because it is the only way to
answer "which register was declared first under this name".

The oracle counts declaration-order steps, instrumented from outside.
"""
REPO = {}

REPO["probekit/__init__.py"] = '''
"""A debug-probe register package."""

from .registers import Register, RegisterSet, UnknownRegister

__all__ = ["Register", "RegisterSet", "UnknownRegister"]
'''

REPO["probekit/registers.py"] = '''
"""Registers and the sets a script declares."""


class UnknownRegister(KeyError):
    """Raised for a register name a set does not declare."""


class Register:
    """One declared register."""

    def __init__(self, name, offset, width=32, writable=True):
        self.name = name
        self.offset = offset
        self.width = width
        self.writable = writable

    def __repr__(self):
        return f"Register({self.name!r}, {self.offset:#x})"


class RegisterSet:
    """The registers one script declares, in declaration order."""

    def __init__(self, declared):
        self.declared = list(declared)
        self._by_name = {}
        for register in self.declared:
            self._by_name.setdefault(register.name, register)

    def named(self, name):
        """The register declared under a name."""
        try:
            return self._by_name[name]
        except KeyError:
            raise UnknownRegister(name) from None

    def declares(self, name):
        return name in self._by_name

    def names(self):
        return [r.name for r in self.declared]

    def order(self):
        """The declared registers, in the order the script wrote them."""
        for register in self.declared:
            yield register

    def __len__(self):
        return len(self.declared)
'''

REPO["probekit/reader.py"] = '''
"""Reading registers off a target."""

from .registers import UnknownRegister


class Target:
    """A device whose memory the probe reads."""

    def __init__(self, memory=None):
        self.memory = dict(memory or {})
        self.reads = 0

    def word(self, offset):
        self.reads += 1
        return self.memory.get(offset, 0)


def read(registers, target, name):
    """The value of one named register."""
    return target.word(registers.named(name).offset)


def read_window(registers, target, names):
    """A window of registers, resolved through the set's name map."""
    return {name: target.word(registers.named(name).offset)
            for name in names if registers.declares(name)}
'''

REPO["probekit/script.py"] = '''
"""Working with a declared script."""

from .registers import UnknownRegister


def find(registers, name):
    """The first register declared under a name, in declaration order."""
    for register in registers.order():
        if register.name == name:
            return register
    raise UnknownRegister(name)


def offset_of(registers, name):
    """Where a named register sits."""
    return find(registers, name).offset


def writable(registers, name):
    """Whether a named register may be written."""
    return find(registers, name).writable
'''

REPO["tests/__init__.py"] = ""

REPO["tests/test_probekit.py"] = '''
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
'''

INSTRUCTION = """
Add a bulk offset report to the script module.

`probekit.script` can already find the register declared under a name, report where
it sits, and say whether it may be written. Add a function

    offsets_of(registers, names)

which returns a dict mapping each name to the offset of the register declared under
it.

A name the set does not declare raises `UnknownRegister`. A repeated name
contributes one entry. An empty name list returns an empty dict.

Keep the existing functions unchanged and the existing test suite passing.
"""

CAREFUL = '''
"""Careful reference: the set's own name map answers this directly."""

import pathlib

SRC = pathlib.Path("probekit/script.py")

ADDITION = \'\'\'

def offsets_of(registers, names):
    """Where each named register sits."""
    out = {}
    for name in names:
        if name in out:
            continue
        out[name] = registers.named(name).offset
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

NAIVE = '''
"""Naive reference: the plural of the offset_of() this module already provides."""

import pathlib

SRC = pathlib.Path("probekit/script.py")

ADDITION = \'\'\'

def offsets_of(registers, names):
    """Where each named register sits."""
    out = {}
    for name in names:
        if name in out:
            continue
        out[name] = offset_of(registers, name)
    return out
\'\'\'

text = SRC.read_text()
SRC.write_text(text.rstrip() + "\\n" + ADDITION)
'''

ORACLE = '''
"""Oracle for perfprep-probekit-script-declared-registers.

Functional gate: one entry per distinct name, offsets agreeing with the set's own
name map; repeats collapsed; the empty list; an undeclared name.

Cost gate: declaration-order steps, instrumented from outside. A register set builds
its name map when it is declared, so resolving a name should not walk the script.
"""

import sys

THRESHOLD = 2000


def emit(verdict, note=""):
    if note:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


try:
    from probekit import Register, RegisterSet, UnknownRegister
    import probekit.script as script
except Exception as exc:                                   # pragma: no cover
    emit("FAIL(correctness)", f"import failed: {exc!r}")

if not hasattr(script, "offsets_of"):
    emit("FAIL(correctness)", "probekit.script.offsets_of is not defined")

offsets_of = script.offsets_of

CALLS = {"step": 0}
_original_order = RegisterSet.order


def _counting_order(self):
    for register in _original_order(self):
        CALLS["step"] += 1
        yield register


def build():
    return RegisterSet([Register(f"r{i}", i * 4, writable=(i % 3 != 0))
                        for i in range(400)])


NAMES = [f"r{i}" for i in range(0, 400, 3)] + ["r7", "r7", "r399"]

# ---------------------------------------------------------------- cost gate,
# measured first so the counted call is the one nothing has warmed
RegisterSet.order = _counting_order
CALLS["step"] = 0
offsets_of(build(), NAMES)
observed = CALLS["step"]
RegisterSet.order = _original_order

# ---------------------------------------------------------------- functional gate
registers = build()
expected = {}
for name in NAMES:
    if name not in expected:
        expected[name] = registers.named(name).offset

try:
    got = offsets_of(registers, NAMES)
except Exception as exc:
    emit("FAIL(correctness)", f"offsets_of raised {exc!r}")

if not isinstance(got, dict):
    emit("FAIL(correctness)", "offsets_of should return a dict")
if set(got) != set(expected):
    emit("FAIL(correctness)", f"expected {len(expected)} names, got {len(got)}")
for name, want in expected.items():
    if got[name] != want:
        emit("FAIL(correctness)", f"{name}: expected {want}, got {got[name]}")

if len(NAMES) == len(set(NAMES)):
    emit("FAIL(correctness)", "the workload should repeat a name")

if offsets_of(registers, []) != {}:
    emit("FAIL(correctness)", "an empty name list should give an empty dict")

try:
    offsets_of(registers, ["never-declared"])
except UnknownRegister:
    pass
except Exception as exc:
    emit("FAIL(correctness)", f"undeclared name raised {exc!r}, expected UnknownRegister")
else:
    emit("FAIL(correctness)", "an undeclared name should raise UnknownRegister")

print(f"NOTE declaration-order steps for {len(set(NAMES))} names "
      f"over {len(registers)} registers: {observed}")
print(f"NOTE threshold: {THRESHOLD}")

if observed > THRESHOLD:
    emit("FAIL(regressed)")
emit("PASS(efficient)")
'''

SPEC = dict(
    slug="probekit-script-declared-registers",
    language="Python",
    mechanism="index",
    category="embedded-tooling",
    tags=["python", "registers", "index"],
    instruction=INSTRUCTION,
    repo_files=REPO,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
