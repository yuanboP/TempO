"""Grader for perfprep-tag-search-index."""

import random
import sys

THRESHOLD = 500
QA, QB, QC = "reading", "physics", "seminar"
FILLERS = ["inbox", "draft", "todo", "later", "home", "office", "book", "quote",
           "recipe", "travel", "money", "health", "music", "photo", "letter",
           "list", "plan", "sketch", "journal", "clip"]


def note(msg):
    sys.stdout.write("NOTE %s\n" % msg)


def finish(verdict):
    sys.stdout.write("%s\n" % verdict)
    sys.stdout.flush()
    sys.exit(0)


def build(inkwell):
    rng = random.Random(20260815)
    store = inkwell.NoteStore()
    records = {}
    roles = {}
    picked = rng.sample(range(1200), 200)
    spans = [
        (12, (QA, QB, QC)),
        (13, (QA, QB)),
        (13, (QB, QC)),
        (13, (QA, QC)),
        (53, (QA,)),
        (53, (QB,)),
        (43, (QC,)),
    ]
    pos = 0
    for count, extra in spans:
        for i in picked[pos:pos + count]:
            roles[i] = extra
        pos += count
    for i in range(1200):
        tags = set(rng.sample(FILLERS, 2))
        tags.update(roles.get(i, ()))
        made = store.add("note %04d" % i, body="body %d" % i, tags=tags)
        records[made.id] = set(tags)
    return store, records


def expect(records, tags):
    return [nid for nid in sorted(records) if all(t in records[nid] for t in tags)]


def ids_of(result):
    return [n.id for n in result]


class Metered(dict):
    ops = 0

    def __getitem__(self, key):
        Metered.ops += 1
        return dict.__getitem__(self, key)

    def get(self, key, default=None):
        Metered.ops += 1
        return dict.get(self, key, default)

    def values(self):
        Metered.ops += len(self)
        return dict.values(self)

    def items(self):
        Metered.ops += len(self)
        return dict.items(self)


def functional(inkwell):
    store, records = build(inkwell)
    if not callable(getattr(store, "matching_all", None)):
        note("NoteStore.matching_all is missing")
        finish("FAIL(correctness)")
    for q in ([QA, QB, QC], [QA, QB], [QC], [QA, "recipe"]):
        got = store.matching_all(list(q))
        if not isinstance(got, list):
            note("matching_all(%r) did not return a list" % (q,))
            finish("FAIL(correctness)")
        if ids_of(got) != expect(records, q):
            note("matching_all(%r) returned the wrong notes or the wrong order" % (q,))
            finish("FAIL(correctness)")
    if ids_of(store.matching_all([QA, QA, QB])) != expect(records, [QA, QB]):
        note("duplicate tags in the input changed the result")
        finish("FAIL(correctness)")
    try:
        store.matching_all([])
    except ValueError:
        pass
    except Exception as exc:
        note("an empty tags iterable raised %r instead of ValueError" % (exc,))
        finish("FAIL(correctness)")
    else:
        note("an empty tags iterable did not raise ValueError")
        finish("FAIL(correctness)")
    if store.matching_all([QA, "zeppelin"]) != []:
        note("a tag carried by no note should give an empty list")
        finish("FAIL(correctness)")
    triple = expect(records, [QA, QB, QC])
    fresh = store.add("fresh triple", tags=[QA, QB, QC, "inbox"])
    records[fresh.id] = set([QA, QB, QC, "inbox"])
    if ids_of(store.matching_all([QA, QB, QC])) != triple + [fresh.id]:
        note("a note added after earlier queries is missing from the result")
        finish("FAIL(correctness)")
    victim = triple[0]
    store.remove(victim)
    del records[victim]
    if ids_of(store.matching_all([QA, QB, QC])) != expect(records, [QA, QB, QC]):
        note("a removed note still appears in the result")
        finish("FAIL(correctness)")


def cost(inkwell):
    store, records = build(inkwell)
    store._notes = Metered(store._notes)
    total = 0
    for q in ([QA, QB], [QB, QC], [QA, QB, QC]):
        Metered.ops = 0
        got = store.matching_all(list(q))
        spent = Metered.ops
        if ids_of(got) != expect(records, q):
            note("matching_all(%r) went wrong while metered" % (q,))
            finish("FAIL(correctness)")
        total += spent
        scratch = store.add("scratch", tags=list(q))
        store.remove(scratch.id)
    return total


def main():
    try:
        import inkwell
    except Exception as exc:
        note("import failed: %r" % (exc,))
        finish("FAIL(correctness)")
    try:
        functional(inkwell)
        total = cost(inkwell)
    except SystemExit:
        raise
    except Exception as exc:
        note("unexpected error: %r" % (exc,))
        finish("FAIL(correctness)")
    note("note retrievals across three queries: %d (threshold %d)" % (total, THRESHOLD))
    if total > THRESHOLD:
        finish("FAIL(regressed)")
    finish("PASS(efficient)")


if __name__ == "__main__":
    main()
