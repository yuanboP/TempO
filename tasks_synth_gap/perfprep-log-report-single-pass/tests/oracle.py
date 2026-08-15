"""Grader for perfprep-log-report-single-pass."""

import builtins
import os
import sys
import tempfile
import traceback
from datetime import datetime

THRESHOLD = 6


def emit(verdict, notes):
    for note in notes:
        print("NOTE " + note)
    print(verdict)
    sys.exit(0)


def make_big(dirpath):
    rows = []
    lines = []
    seed = 987654321

    def rand(mod):
        nonlocal seed
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        return seed % mod

    choices = ("DEBUG", "INFO", "INFO", "WARNING", "INFO", "ERROR", "DEBUG", "CRITICAL")
    for i in range(480):
        if i < 80:
            service = "svc-%02d" % (i % 40)
        else:
            service = "svc-%02d" % rand(40)
        level = choices[rand(8)]
        day = 15 if rand(6) == 0 else 14
        ts = datetime(2026, 3, day, rand(24), rand(60), rand(60))
        rows.append((ts, service, level))
        lines.append("%s %s %s request handled in %dms" % (
            ts.strftime("%Y-%m-%dT%H:%M:%S"), service, level, rand(900)))
        if i % 53 == 0:
            lines.append("stray text that is not a log line")
        if i % 71 == 0:
            lines.append("")
        if i % 97 == 0:
            lines.append("2026-03-14T09:00:00 svc-00 NOTICE unknown level")
    path = os.path.join(dirpath, "app.log")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")
    return path, rows


def expected_from(rows):
    levels = {}
    services = {}
    hours = {}
    first = last = None
    for ts, service, level in rows:
        levels[level] = levels.get(level, 0) + 1
        services[service] = services.get(service, 0) + 1
        hours[ts.hour] = hours.get(ts.hour, 0) + 1
        if first is None or ts < first:
            first = ts
        if last is None or ts > last:
            last = ts
    if hours:
        top = max(hours.values())
        busiest = min(h for h, n in hours.items() if n == top)
    else:
        busiest = None
    return {
        "entries": len(rows),
        "levels": {k: levels[k] for k in sorted(levels)},
        "services": {k: services[k] for k in sorted(services)},
        "busiest_hour": busiest,
        "span": None if first is None else (first, last),
    }


def mismatch(got, want):
    if not isinstance(got, dict):
        return "summarize returned %r, not a dict" % type(got).__name__
    if set(got) != set(want):
        return "keys are %r, wanted %r" % (sorted(map(str, got)), sorted(want))
    for key in ("entries", "busiest_hour"):
        if got[key] != want[key]:
            return "%s is %r, wanted %r" % (key, got[key], want[key])
    if want["span"] is None:
        if got["span"] is not None:
            return "span is %r, wanted None" % (got["span"],)
    else:
        if not isinstance(got["span"], tuple) or tuple(got["span"]) != want["span"]:
            return "span is %r, wanted %r" % (got["span"], want["span"])
    for key in ("levels", "services"):
        if not isinstance(got[key], dict) or dict(got[key]) != want[key]:
            return "%s is %r, wanted %r" % (key, got[key], want[key])
        if list(got[key]) != list(want[key]):
            return "%s keys are not in alphabetical order" % key
    return None


def main():
    sys.path.insert(0, os.getcwd())
    notes = []

    try:
        import loglens.parser as parser_mod
        import loglens.stats as stats_mod
    except Exception:
        notes.append("import failed: " + traceback.format_exc().strip().replace("\n", " | "))
        emit("FAIL(correctness)", notes)

    summarize = getattr(stats_mod, "summarize", None)
    if not callable(summarize):
        notes.append("loglens.stats.summarize is missing")
        emit("FAIL(correctness)", notes)

    workdir = tempfile.mkdtemp(prefix="oracle-")
    big_path, rows = make_big(workdir)
    cases = [("populated log", big_path, expected_from(rows))]

    empty_path = os.path.join(workdir, "empty.log")
    with open(empty_path, "w", encoding="utf-8") as handle:
        handle.write("")
    cases.append(("empty log", empty_path, expected_from([])))

    junk_path = os.path.join(workdir, "junk.log")
    with open(junk_path, "w", encoding="utf-8") as handle:
        handle.write("nothing here parses\n\n2026-03-14T09:00:00 svc-00 NOTICE nope\n")
    cases.append(("log with only malformed lines", junk_path, expected_from([])))

    tie_path = os.path.join(workdir, "tie.log")
    tie_rows = [
        (datetime(2026, 3, 14, 4, 0, 0), "api", "INFO"),
        (datetime(2026, 3, 14, 4, 30, 0), "api", "WARNING"),
        (datetime(2026, 3, 14, 11, 0, 0), "auth", "INFO"),
        (datetime(2026, 3, 14, 11, 45, 0), "api", "ERROR"),
        (datetime(2026, 3, 14, 20, 0, 0), "auth", "INFO"),
    ]
    with open(tie_path, "w", encoding="utf-8") as handle:
        for ts, service, level in tie_rows:
            handle.write("%s %s %s m\n" % (ts.strftime("%Y-%m-%dT%H:%M:%S"), service, level))
    cases.append(("tied busiest hour", tie_path, expected_from(tie_rows)))

    single_path = os.path.join(workdir, "single.log")
    single_rows = [(datetime(2026, 3, 14, 23, 59, 59), "cron", "CRITICAL")]
    with open(single_path, "w", encoding="utf-8") as handle:
        handle.write("2026-03-14T23:59:59 cron CRITICAL out of disk\n")
    cases.append(("single-entry log", single_path, expected_from(single_rows)))

    for label, path, want in cases:
        try:
            got = summarize(path)
        except Exception:
            notes.append("summarize raised on %s: %s" % (
                label, traceback.format_exc().strip().replace("\n", " | ")))
            emit("FAIL(correctness)", notes)
        problem = mismatch(got, want)
        if problem is not None:
            notes.append("wrong answer on %s: %s" % (label, problem))
            emit("FAIL(correctness)", notes)
        notes.append("correct on %s" % label)

    missing = os.path.join(workdir, "absent.log")
    try:
        summarize(missing)
        notes.append("summarize of a missing file did not raise FileNotFoundError")
        emit("FAIL(correctness)", notes)
    except FileNotFoundError:
        notes.append("correct on missing file")
    except Exception:
        notes.append("missing file raised the wrong exception: " +
                     traceback.format_exc().strip().replace("\n", " | "))
        emit("FAIL(correctness)", notes)

    original = parser_mod.iter_entries
    iter_calls = {"n": 0}

    def counted(path, *args, **kwargs):
        iter_calls["n"] += 1
        return original(path, *args, **kwargs)

    for mod in list(sys.modules.values()):
        if mod is None:
            continue
        try:
            names = dir(mod)
        except Exception:
            continue
        for name in names:
            try:
                if getattr(mod, name, None) is original:
                    setattr(mod, name, counted)
            except Exception:
                pass

    target = os.path.abspath(big_path)
    open_calls = {"n": 0}
    real_open = builtins.open

    def counting_open(file, *args, **kwargs):
        try:
            if os.path.abspath(os.fspath(file)) == target:
                open_calls["n"] += 1
        except Exception:
            pass
        return real_open(file, *args, **kwargs)

    builtins.open = counting_open
    try:
        summarize(big_path)
    except Exception:
        builtins.open = real_open
        notes.append("summarize raised while metered: " +
                     traceback.format_exc().strip().replace("\n", " | "))
        emit("FAIL(correctness)", notes)
    finally:
        builtins.open = real_open

    score = max(iter_calls["n"], open_calls["n"])
    notes.append("passes over the log during one summarize call: %d "
                 "(iter_entries calls %d, file opens %d)" % (
                     score, iter_calls["n"], open_calls["n"]))
    notes.append("threshold: %d" % THRESHOLD)
    if score > THRESHOLD:
        emit("FAIL(regressed)", notes)
    emit("PASS(efficient)", notes)


if __name__ == "__main__":
    main()
