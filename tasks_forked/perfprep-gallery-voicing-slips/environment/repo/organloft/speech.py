from .pipes import Pipe

_voiced = {}


def speech_pipe(pipe):
    load = 0.0
    foot = max(pipe.diameter, 1.0)
    overtones = pipe.mouths + 2
    for harmonic in range(1, overtones + 1):
        partial = pipe.length / harmonic
        load += (foot / 8.0) * (1.0 / harmonic) * (max(partial, 1.0) / 100.0) ** 0.5
    return load


def rank_load(unit):
    marker = id(unit)
    if marker in _voiced:
        return _voiced[marker]
    total = 0.0
    pending = [unit]
    while pending:
        cur = pending.pop()
        if isinstance(cur, Pipe):
            total += speech_pipe(cur)
            continue
        pending.extend(cur.members)
    _voiced[marker] = total
    return total


def load_for(unit):
    return rank_load(unit)
