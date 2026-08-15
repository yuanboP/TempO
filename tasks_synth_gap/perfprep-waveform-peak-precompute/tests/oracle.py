import sys

BLOCK = 512
LIMIT = 10000


def note(message):
    print("NOTE " + message)


def reference(data, threshold):
    out = []
    run = None
    n = len(data)
    for start in range(0, n, BLOCK):
        stop = min(start + BLOCK, n)
        silent = True
        for value in data[start:stop]:
            if value < 0.0:
                value = -value
            if value >= threshold:
                silent = False
                break
        if silent:
            if run is None:
                run = start
        elif run is not None:
            out.append((run, start))
            run = None
    if run is not None:
        out.append((run, n))
    return out


def normalise(result):
    pairs = []
    for item in result:
        first, second = item
        pairs.append((int(first), int(second)))
    return pairs


def main():
    try:
        from tapedeck.clip import Clip
        from tapedeck import levels
    except Exception as exc:
        note("import failed: %r" % (exc,))
        print("FAIL(correctness)")
        return
    find = getattr(levels, "find_silence", None)
    if find is None:
        note("tapedeck.levels.find_silence is missing")
        print("FAIL(correctness)")
        return

    tone = [0.6] * 1500
    hiss = [0.003, -0.003] * 800
    zeros = [0.0] * 2600
    mix = tone + zeros + tone + hiss + [0.25] + zeros
    cases = [
        (mix, 0.01),
        (mix, 0.005),
        (mix, 0.9),
        ([], 0.1),
        ([0.0] * 1300, 0.5),
        ([0.9] * 700, 0.5),
        ([0.25] * 512 + [0.0] * 512, 0.25),
        ([-0.2] * 512, 0.25),
        ([-0.2] * 512, 0.1),
        ([0.05] * 100, 0.1),
    ]
    for data, threshold in cases:
        clip = Clip("probe", data, 44100)
        try:
            got = normalise(find(clip, threshold))
        except Exception as exc:
            note("raised %r on a valid call (len %d, threshold %r)" % (exc, len(data), threshold))
            print("FAIL(correctness)")
            return
        want = reference(data, threshold)
        if got != want:
            note("wrong ranges for len %d threshold %r: got %r want %r" % (len(data), threshold, got[:5], want[:5]))
            print("FAIL(correctness)")
            return

    probe = Clip("probe", [0.1] * 10, 44100)
    for bad in (0, -1, -0.25):
        try:
            find(probe, bad)
            note("no ValueError for threshold %r" % (bad,))
            print("FAIL(correctness)")
            return
        except ValueError:
            pass
        except Exception as exc:
            note("wrong error for threshold %r: %r" % (bad, exc))
            print("FAIL(correctness)")
            return

    counter = {"touched": 0}

    class Counted(list):
        def __getitem__(self, key):
            out = list.__getitem__(self, key)
            if isinstance(key, slice):
                counter["touched"] += len(out)
            else:
                counter["touched"] += 1
            return out

        def __iter__(self):
            plain = list.__iter__(self)
            for value in plain:
                counter["touched"] += 1
                yield value

    big = []
    for i in range(240000):
        if (i // 5000) % 2 == 0:
            big.append(0.5)
        else:
            big.append(0.002)
    clip = Clip("big", big, 44100)
    clip._data = Counted(clip._data)
    counter["touched"] = 0
    for threshold in (0.01, 0.1, 0.7):
        try:
            got = normalise(find(clip, threshold))
        except Exception as exc:
            note("raised %r on the large clip (threshold %r)" % (exc, threshold))
            print("FAIL(correctness)")
            return
        want = reference(big, threshold)
        if got != want:
            note("wrong ranges on the large clip at threshold %r" % (threshold,))
            print("FAIL(correctness)")
            return
    score = counter["touched"]
    note("raw samples touched across three find_silence calls: %d (limit %d)" % (score, LIMIT))
    if score > LIMIT:
        print("FAIL(regressed)")
    else:
        print("PASS(efficient)")


main()
