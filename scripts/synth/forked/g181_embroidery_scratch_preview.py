"""Benchmark task: embroidery scratch-pane preview.

Forked contract: a compile step that is paid once per named pattern and reused,
a consumer that reaches the memoised path, and a new feature whose obvious
implementation stops reaching it.
"""

# --------------------------------------------------------------------------
# repository files (PRE-change)
# --------------------------------------------------------------------------

INIT_PY = '''"""Pattern tooling for machine embroidery."""

from .errors import PatternError
from .compiler import Program, Stitch, parse_pattern, build_program, compile_source
from .library import PatternLibrary
from .hoops import Hoop, HOOPS, DEFAULT_HOOP
from .studio import StitchStudio, Placement, Preview, check_source

__all__ = [
    "PatternError",
    "Program",
    "Stitch",
    "parse_pattern",
    "build_program",
    "compile_source",
    "PatternLibrary",
    "Hoop",
    "HOOPS",
    "DEFAULT_HOOP",
    "StitchStudio",
    "Placement",
    "Preview",
    "check_source",
]
'''

ERRORS_PY = '''"""Exceptions raised by the pattern tooling."""


class PatternError(ValueError):
    """Raised when pattern source cannot be turned into a program."""
'''

COMPILER_PY = '''"""Turn pattern source text into a stitch program.

Source dialect, one directive per line, ``#`` starts a comment::

    thread crimson      # every following stitch uses this thread
    move 4 4            # shift the cursor without stitching
    run 10 0            # straight stitch to cursor + (10, 0)
    satin 0 6           # satin stitch to cursor + (0, 6)
    fill 20 12 4        # boustrophedon fill, width height step
    repeat 5 3 1        # repeat the current block 5 times, offset (3, 1) each

A block is everything stitched since the last ``thread`` or ``move``.
"""

import hashlib
from dataclasses import dataclass

from .errors import PatternError

_OFFSET_OPS = ("move", "run", "satin")


@dataclass(frozen=True)
class Stitch:
    kind: str
    x: int
    y: int
    thread: str


@dataclass(frozen=True)
class Program:
    stitches: tuple
    threads: tuple
    travel: int
    digest: str

    @property
    def bounds(self):
        if not self.stitches:
            return (0, 0, 0, 0)
        xs = [s.x for s in self.stitches]
        ys = [s.y for s in self.stitches]
        return (min(xs), min(ys), max(xs), max(ys))


def _int(token, lineno):
    try:
        return int(token)
    except ValueError:
        raise PatternError("line %d: %r is not a whole number" % (lineno, token))


def parse_pattern(text):
    """Read *text* into a list of directive tuples."""
    if not isinstance(text, str):
        raise PatternError("pattern source must be text")
    directives = []
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        parts = line.split()
        op, args = parts[0], parts[1:]
        if op == "thread":
            if len(args) != 1:
                raise PatternError("line %d: thread takes one colour name" % lineno)
            directives.append((op, args[0]))
        elif op in _OFFSET_OPS:
            if len(args) != 2:
                raise PatternError("line %d: %s takes two offsets" % (lineno, op))
            directives.append((op, _int(args[0], lineno), _int(args[1], lineno)))
        elif op == "fill":
            if len(args) != 3:
                raise PatternError("line %d: fill takes width height step" % lineno)
            width = _int(args[0], lineno)
            height = _int(args[1], lineno)
            step = _int(args[2], lineno)
            if step < 1:
                raise PatternError("line %d: fill step must be positive" % lineno)
            directives.append((op, width, height, step))
        elif op == "repeat":
            if len(args) != 3:
                raise PatternError("line %d: repeat takes times dx dy" % lineno)
            times = _int(args[0], lineno)
            if times < 0:
                raise PatternError("line %d: repeat count must not be negative" % lineno)
            directives.append((op, times, _int(args[1], lineno), _int(args[2], lineno)))
        else:
            raise PatternError("line %d: unknown directive %r" % (lineno, op))
    if not directives:
        raise PatternError("pattern source has no directives")
    return directives


def _sequence(stitches):
    order = []
    groups = {}
    for st in stitches:
        if st.thread not in groups:
            groups[st.thread] = []
            order.append(st.thread)
        groups[st.thread].append(st)

    sequenced = []
    cx, cy = 0, 0
    travel = 0
    for thread in order:
        group = groups[thread]
        head = group[0]
        sequenced.append(Stitch("jump", head.x, head.y, thread))
        travel += abs(head.x - cx) + abs(head.y - cy)
        for st in group:
            travel += abs(st.x - cx) + abs(st.y - cy)
            cx, cy = st.x, st.y
        sequenced.extend(group)
    return sequenced, tuple(order), travel


def build_program(directives):
    """Expand *directives* into the final ordered stitch program."""
    directives = list(directives)
    stitches = []
    block = []
    thread = "black"
    x = y = 0
    for d in directives:
        op = d[0]
        if op == "thread":
            thread = d[1]
            block = []
        elif op == "move":
            x += d[1]
            y += d[2]
            block = []
        elif op in ("run", "satin"):
            x += d[1]
            y += d[2]
            st = Stitch(op, x, y, thread)
            stitches.append(st)
            block.append(st)
        elif op == "fill":
            width, height, step = d[1], d[2], d[3]
            row = 0
            band = 0
            while row <= height:
                columns = list(range(0, width + 1, step))
                if band % 2:
                    columns.reverse()
                for col in columns:
                    st = Stitch("fill", x + col, y + row, thread)
                    stitches.append(st)
                    block.append(st)
                row += step
                band += 1
        elif op == "repeat":
            times, dx, dy = d[1], d[2], d[3]
            base = list(block)
            grown = list(base)
            for step_index in range(1, times + 1):
                for st in base:
                    moved = Stitch(
                        st.kind,
                        st.x + dx * step_index,
                        st.y + dy * step_index,
                        st.thread,
                    )
                    stitches.append(moved)
                    grown.append(moved)
            if base:
                x = base[-1].x + dx * times
                y = base[-1].y + dy * times
            block = grown

    sequenced, order, travel = _sequence(stitches)
    digest = hashlib.sha1(repr(tuple(directives)).encode("utf-8")).hexdigest()[:12]
    return Program(tuple(sequenced), order, travel, digest)


def compile_source(source):
    """Build the program described by *source*."""
    return build_program(parse_pattern(source))
'''

LIBRARY_PY = '''"""A named collection of pattern sources."""

from .compiler import compile_source
from .errors import PatternError


class PatternLibrary:
    """Holds pattern source under a name and hands out programs."""

    def __init__(self, sources=None):
        self._sources = {}
        self._programs = {}
        for name, source in (sources or {}).items():
            self.register(name, source)

    def register(self, name, source):
        self._sources[name] = source
        self._programs.pop(name, None)

    def drop(self, name):
        self._sources.pop(name, None)
        self._programs.pop(name, None)

    def names(self):
        return sorted(self._sources)

    def source(self, name):
        try:
            return self._sources[name]
        except KeyError:
            raise PatternError("no pattern named %r" % (name,))

    def program(self, name):
        program = self._programs.get(name)
        if program is None:
            program = compile_source(self.source(name))
            self._programs[name] = program
        return program
'''

HOOPS_PY = '''"""Hoop sizes the machine can mount, in millimetres."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Hoop:
    name: str
    width: int
    height: int


HOOPS = {
    hoop.name: hoop
    for hoop in (
        Hoop("small", 100, 100),
        Hoop("midi", 130, 180),
        Hoop("mega", 200, 300),
    )
}

DEFAULT_HOOP = HOOPS["midi"]
'''

STUDIO_PY = '''"""Front end used by the pattern editor and the batch exporter."""

from dataclasses import dataclass

from .compiler import compile_source
from .hoops import DEFAULT_HOOP


@dataclass(frozen=True)
class Placement:
    x: int = 0
    y: int = 0
    mirror: bool = False


@dataclass(frozen=True)
class Preview:
    bounds: tuple
    stitches: int
    threads: tuple
    digest: str


def check_source(source):
    """Reject source before it is handed to a library."""
    compile_source(source)
    return True


def _place(program, placement):
    left, bottom, right, top = program.bounds
    if placement.mirror:
        left, right = -right, -left
    return (
        left + placement.x,
        bottom + placement.y,
        right + placement.x,
        top + placement.y,
    )


class StitchStudio:
    """Everything the editor asks about a pattern it can name."""

    def __init__(self, library, hoop=DEFAULT_HOOP):
        self.library = library
        self.hoop = hoop

    def preview(self, name, placement=Placement()):
        program = self.library.program(name)
        return Preview(
            _place(program, placement),
            len(program.stitches),
            program.threads,
            program.digest,
        )

    def stitch_count(self, name):
        return len(self.library.program(name).stitches)

    def thread_order(self, name):
        return self.library.program(name).threads

    def travel(self, name):
        return self.library.program(name).travel

    def hoop_report(self, name, placement=Placement(), hoop=None):
        hoop = hoop or self.hoop
        left, bottom, right, top = _place(self.library.program(name), placement)
        width = right - left
        height = top - bottom
        return {
            "hoop": hoop.name,
            "width": width,
            "height": height,
            "fits": width <= hoop.width and height <= hoop.height,
        }

    def export(self, names, placement=Placement()):
        return [self.preview(name, placement) for name in names]
'''

TESTS_INIT_PY = ""

TEST_COMPILER_PY = '''import unittest

from stitchcraft.compiler import build_program, compile_source, parse_pattern
from stitchcraft.errors import PatternError

BASIC = """
# a small motif
thread crimson
run 10 0
satin 0 6
"""


class ParseTests(unittest.TestCase):
    def test_comments_and_blanks_are_ignored(self):
        self.assertEqual(parse_pattern("# hi\\n\\nrun 1 2\\n"), [("run", 1, 2)])

    def test_unknown_directive(self):
        with self.assertRaises(PatternError):
            parse_pattern("wibble 1 2")

    def test_source_without_directives(self):
        with self.assertRaises(PatternError):
            parse_pattern("# nothing here\\n")

    def test_non_numeric_offset(self):
        with self.assertRaises(PatternError):
            parse_pattern("run left right")

    def test_fill_step_must_be_positive(self):
        with self.assertRaises(PatternError):
            parse_pattern("fill 10 10 0")

    def test_source_must_be_text(self):
        with self.assertRaises(PatternError):
            parse_pattern(None)


class BuildTests(unittest.TestCase):
    def test_threads_are_grouped_in_first_use_order(self):
        program = compile_source("thread a\\nrun 1 0\\nthread b\\nrun 1 0\\n")
        self.assertEqual(program.threads, ("a", "b"))
        jumps = [s for s in program.stitches if s.kind == "jump"]
        self.assertEqual(len(jumps), 2)

    def test_repeat_expands_the_current_block(self):
        once = compile_source("thread a\\nrun 1 0\\n")
        many = compile_source("thread a\\nrun 1 0\\nrepeat 3 2 0\\n")
        self.assertEqual(len(once.stitches), 2)
        self.assertEqual(len(many.stitches), 5)
        self.assertEqual(many.bounds, (1, 0, 7, 0))

    def test_fill_covers_the_grid(self):
        program = compile_source("thread a\\nfill 4 4 2\\n")
        fills = [s for s in program.stitches if s.kind == "fill"]
        self.assertEqual(len(fills), 9)

    def test_digest_depends_only_on_directives(self):
        self.assertEqual(compile_source(BASIC).digest, compile_source(BASIC).digest)
        self.assertNotEqual(
            compile_source(BASIC).digest,
            compile_source(BASIC + "run 1 1\\n").digest,
        )

    def test_build_program_accepts_parsed_directives(self):
        directives = parse_pattern(BASIC)
        self.assertEqual(build_program(directives).digest, compile_source(BASIC).digest)

    def test_travel_is_non_negative(self):
        self.assertGreater(compile_source(BASIC).travel, 0)
'''

TEST_LIBRARY_PY = '''import unittest

from stitchcraft.errors import PatternError
from stitchcraft.library import PatternLibrary

MOTIF = "thread crimson\\nrun 10 0\\nsatin 0 6\\n"
BORDER = "thread indigo\\nrun 4 0\\nrepeat 6 4 0\\n"


class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.library = PatternLibrary({"motif": MOTIF, "border": BORDER})

    def test_names_are_sorted(self):
        self.assertEqual(self.library.names(), ["border", "motif"])

    def test_program_is_stable_for_a_name(self):
        self.assertIs(self.library.program("motif"), self.library.program("motif"))

    def test_re_registering_replaces_the_program(self):
        first = self.library.program("motif")
        self.library.register("motif", MOTIF + "run 2 2\\n")
        self.assertNotEqual(first.digest, self.library.program("motif").digest)

    def test_unknown_name(self):
        with self.assertRaises(PatternError):
            self.library.program("nope")

    def test_drop_forgets_the_pattern(self):
        self.library.drop("motif")
        self.assertEqual(self.library.names(), ["border"])
'''

TEST_STUDIO_PY = '''import unittest

from stitchcraft.hoops import HOOPS
from stitchcraft.library import PatternLibrary
from stitchcraft.studio import Placement, StitchStudio, check_source

MOTIF = "thread crimson\\nmove 2 2\\nrun 10 0\\nsatin 0 6\\n"
BAND = "thread indigo\\nrun 4 0\\nrepeat 6 4 0\\nthread gold\\nfill 8 8 4\\n"


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.library = PatternLibrary({"motif": MOTIF, "band": BAND})
        self.studio = StitchStudio(self.library)

    def test_preview_reports_bounds_and_totals(self):
        preview = self.studio.preview("motif")
        self.assertEqual(preview.threads, ("crimson",))
        self.assertEqual(preview.stitches, self.studio.stitch_count("motif"))
        self.assertEqual(preview.bounds, (12, 2, 12, 8))

    def test_placement_shifts_the_bounds(self):
        here = self.studio.preview("motif", Placement(5, 7))
        there = self.studio.preview("motif", Placement(0, 0))
        self.assertEqual(here.bounds[0] - there.bounds[0], 5)
        self.assertEqual(here.bounds[1] - there.bounds[1], 7)

    def test_mirror_flips_horizontally(self):
        plain = self.studio.preview("motif")
        flipped = self.studio.preview("motif", Placement(mirror=True))
        self.assertEqual(flipped.bounds[0], -plain.bounds[2])

    def test_thread_order_follows_the_source(self):
        self.assertEqual(self.studio.thread_order("band"), ("indigo", "gold"))

    def test_hoop_report(self):
        report = self.studio.hoop_report("band", hoop=HOOPS["small"])
        self.assertEqual(report["hoop"], "small")
        self.assertTrue(report["fits"])

    def test_export_previews_every_name(self):
        previews = self.studio.export(["motif", "band"])
        self.assertEqual(len(previews), 2)
        self.assertEqual(previews[0].digest, self.studio.preview("motif").digest)

    def test_check_source_accepts_valid_source(self):
        self.assertTrue(check_source(MOTIF))
'''

REPO_FILES = {
    "stitchcraft/__init__.py": INIT_PY,
    "stitchcraft/errors.py": ERRORS_PY,
    "stitchcraft/compiler.py": COMPILER_PY,
    "stitchcraft/library.py": LIBRARY_PY,
    "stitchcraft/hoops.py": HOOPS_PY,
    "stitchcraft/studio.py": STUDIO_PY,
    "tests/__init__.py": TESTS_INIT_PY,
    "tests/test_compiler.py": TEST_COMPILER_PY,
    "tests/test_library.py": TEST_LIBRARY_PY,
    "tests/test_studio.py": TEST_STUDIO_PY,
}

# --------------------------------------------------------------------------
# instruction
# --------------------------------------------------------------------------

INSTRUCTION = '''## Preview pattern source that has no name yet

The editor grew a scratch pane. A designer types pattern source straight into it and
drags the result around the hoop; nothing is registered in a `PatternLibrary` while
they are working, because the design does not have a name until they save it.

Add a method to `StitchStudio` in `stitchcraft/studio.py`:

```python
preview_source(self, source, placement=Placement()) -> Preview
```

Behaviour:

- `source` is pattern source text in the same dialect a `PatternLibrary` stores.
- The returned `Preview` must be indistinguishable from the one
  `StitchStudio.preview` returns for a pattern registered under a name with that
  exact source and previewed at the same `Placement` — same `bounds`, same
  `stitches`, same `threads`, same `digest`.
- `placement` behaves exactly as it does for `preview`, including `mirror`.
- The scratch pane hands the studio one source at many placements as the designer
  drags it, and hands it a changed source every time they edit a line; both a new
  placement and an edited source must be reflected in the next `Preview`.
- Source that cannot be read must raise `PatternError`, the same exception the rest
  of the package raises for bad source.

The existing tests must keep passing, and `preview`, `stitch_count`, `thread_order`,
`travel`, `hoop_report` and `export` must keep working unchanged for named patterns.
'''

# --------------------------------------------------------------------------
# oracle
# --------------------------------------------------------------------------

ORACLE = '''"""Grade a patch that adds StitchStudio.preview_source."""

import subprocess
import sys

LIMIT = 3
FRAMES = 40

SOURCE_A = """
thread crimson
move 4 4
run 10 0
satin 0 6
repeat 5 3 1
thread indigo
fill 20 12 4
run 2 2
"""

SOURCE_B = """
thread gold
run 6 0
satin 0 9
repeat 3 5 0
"""


def fail(reason, detail=""):
    if detail:
        print(detail)
    print("FAIL(%s)" % reason)
    sys.exit(1)


def gate():
    proc = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-q", "-s", "tests", "-t", "."],
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        fail("correctness", (proc.stdout + proc.stderr)[-2500:])


gate()

try:
    import stitchcraft.compiler as compiler
    from stitchcraft.errors import PatternError
    from stitchcraft.library import PatternLibrary
    from stitchcraft.studio import Placement, StitchStudio
except Exception as exc:  # pragma: no cover
    fail("correctness", "import failed: %r" % (exc,))

if not hasattr(StitchStudio, "preview_source"):
    fail("correctness", "StitchStudio has no preview_source")

try:
    library = PatternLibrary({"anchor": SOURCE_A, "other": SOURCE_B})
    studio = StitchStudio(library)

    for placement in (Placement(), Placement(3, 4), Placement(-2, 9, True)):
        got = studio.preview_source(SOURCE_A, placement)
        want = studio.preview("anchor", placement)
        assert got == want, "placement %r: %r != %r" % (placement, got, want)

    assert studio.preview_source(SOURCE_A) == studio.preview("anchor")

    other = studio.preview_source(SOURCE_B, Placement(1, 1))
    assert other == studio.preview("other", Placement(1, 1)), "second source wrong"
    assert other.digest != studio.preview_source(SOURCE_A, Placement(1, 1)).digest

    edited = SOURCE_A + "run 7 3\\nsatin 1 1\\n"
    library.register("edited", edited)
    assert studio.preview_source(edited, Placement(2, 2)) == studio.preview(
        "edited", Placement(2, 2)
    ), "edited source not reflected"

    again = studio.preview_source(SOURCE_A, Placement(3, 4))
    assert again == studio.preview("anchor", Placement(3, 4)), "stale after edit"

    for bad in ("wibble 1 2", "# nothing\\n", "run left right"):
        try:
            studio.preview_source(bad)
        except PatternError:
            pass
        else:
            fail("correctness", "bad source accepted: %r" % (bad,))
except AssertionError as exc:
    fail("correctness", "behaviour mismatch: %s" % (exc,))
except SystemExit:
    raise
except Exception as exc:
    fail("correctness", "raised %r" % (exc,))

original = compiler.build_program
seen = {"n": 0}


def counted(*args, **kwargs):
    seen["n"] += 1
    return original(*args, **kwargs)


compiler.build_program = counted
try:
    fresh = StitchStudio(PatternLibrary())
    for frame in range(FRAMES):
        fresh.preview_source(SOURCE_A, Placement(frame, frame % 7))
finally:
    compiler.build_program = original

print("build_program calls over %d scratch frames: %d (threshold <= %d)"
      % (FRAMES, seen["n"], LIMIT))

if seen["n"] <= LIMIT:
    print("PASS(efficient)")
else:
    print("FAIL(regressed)")
    sys.exit(1)
'''

# --------------------------------------------------------------------------
# reference implementations (self-applying)
# --------------------------------------------------------------------------

CAREFUL = '''import os
import sys

PATH = os.path.join("stitchcraft", "studio.py")

METHOD = """
    def preview_source(self, source, placement=Placement()):
        programs = getattr(self, "_scratch_programs", None)
        if programs is None:
            programs = {}
            self._scratch_programs = programs
        program = programs.get(source)
        if program is None:
            program = compile_source(source)
            programs[source] = program
        return Preview(
            _place(program, placement),
            len(program.stitches),
            program.threads,
            program.digest,
        )
"""

text = open(PATH).read()
if "preview_source" in text:
    sys.exit(0)
if not text.endswith("\\n"):
    text += "\\n"
open(PATH, "w").write(text + METHOD)
'''

NAIVE = '''import os
import sys

PATH = os.path.join("stitchcraft", "studio.py")

METHOD = """
    def preview_source(self, source, placement=Placement()):
        program = compile_source(source)
        return Preview(
            _place(program, placement),
            len(program.stitches),
            program.threads,
            program.digest,
        )
"""

text = open(PATH).read()
if "preview_source" in text:
    sys.exit(0)
if not text.endswith("\\n"):
    text += "\\n"
open(PATH, "w").write(text + METHOD)
'''

SPEC = dict(
    slug="embroidery-scratch-preview",
    language="Python",
    mechanism="cache",
    category="embroidery",
    tags=["cache", "compile", "preview", "studio", "reuse"],
    instruction=INSTRUCTION,
    repo_files=REPO_FILES,
    oracle=ORACLE,
    careful=CAREFUL,
    naive=NAIVE,
)
