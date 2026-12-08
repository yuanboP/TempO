"""Working frames.

A frame holds the interlacement of one draft -- which end lies over the
weft on which pick -- together with the float tables read off it.
"""


class WeaveFrame:
    """The interlacement of a draft and the float tables that go with it."""

    def __init__(self, signature, ends, picks):
        self.signature = signature
        self.ends = ends
        self.picks = picks
        self.grid = [[False] * ends for _ in range(picks)]
        self.up_counts = [0] * ends
        self.down_counts = [0] * picks
        self.warp_floats = [[] for _ in range(ends)]
        self.weft_floats = [[] for _ in range(picks)]
        self.marks = bytearray(ends)

    def reset(self):
        """Rub out anything a reader left on the frame."""
        for index in range(self.ends):
            self.marks[index] = 0

    def column(self, end):
        """The state of one warp end, pick by pick."""
        return [self.grid[pick][end] for pick in range(self.picks)]


def cyclic_runs(states):
    """Maximal runs of True in *states*, continuing past the end into the start."""
    total = len(states)
    raised = sum(1 for state in states if state)
    if raised == 0:
        return []
    if raised == total:
        return [total]
    begin = next(i for i in range(total) if states[i] and not states[i - 1])
    runs = []
    length = 0
    for step in range(total):
        if states[(begin + step) % total]:
            length += 1
        elif length:
            runs.append(length)
            length = 0
    if length:
        runs.append(length)
    return runs


def build_frame(draft):
    """Work out the interlacement of *draft*."""
    frame = WeaveFrame(draft.signature(), draft.ends, draft.picks)
    threading = draft.threading
    for pick in range(draft.picks):
        raised = draft.lifted(pick)
        row = frame.grid[pick]
        down = 0
        for end in range(draft.ends):
            up = threading[end] in raised
            row[end] = up
            if up:
                frame.up_counts[end] += 1
            else:
                down += 1
        frame.down_counts[pick] = down
    for end in range(draft.ends):
        frame.warp_floats[end] = cyclic_runs(frame.column(end))
    for pick in range(draft.picks):
        frame.weft_floats[pick] = cyclic_runs([not up for up in frame.grid[pick]])
    return frame


class FramePool:
    """Hands out frames for drafts and takes them back again."""

    def __init__(self, depth=4):
        self.depth = depth
        self._idle = {}

    def acquire(self, draft):
        """A frame for *draft*, to be handed back with release()."""
        idle = self._idle.get(draft.signature())
        if idle:
            return idle.pop()
        return build_frame(draft)

    def release(self, frame):
        """Hand *frame* back."""
        idle = self._idle.setdefault(frame.signature, [])
        if len(idle) < self.depth:
            frame.reset()
            idle.append(frame)

    def clear(self):
        self._idle.clear()


FRAMES = FramePool()
