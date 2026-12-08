"""Turn pattern source text into a stitch program.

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
