"""perfprep-tag-search-index -- The store already maintains _rail, a tag->note-id map kept
current on every add/remove/retag so the navigation rail can show per-tag counts, but that
map is named for the sidebar feature it serves and nothing in the repository calls it an
index. The request -- the notes carrying ALL of several tags -- is the plural of the
existing, correctly named singular helper matching(tag), which answers by scanning every
note in the store; a competent engineer's first draft either intersects matching() calls or
writes the same one-pass scan with a subset test, paying O(total notes) on every query,
while the cheap implementation intersects the _rail id-sets and touches only the notes that
end up in the answer."""

REPO = {}

REPO["inkwell/__init__.py"] = r'''"""Inkwell: a small in-memory note store."""

from .note import Note
from .store import NoteStore
from .sidebar import rail_lines
from .export import to_markdown, export_all
from .slugs import slugify

__all__ = ["Note", "NoteStore", "rail_lines", "to_markdown", "export_all", "slugify"]
'''

REPO["inkwell/note.py"] = r'''"""Note record."""

import time


class Note:
    """A single note: title, body, tags, creation time."""

    def __init__(self, note_id, title, body="", tags=()):
        self.id = note_id
        self.title = title
        self.body = body
        self.tags = frozenset(tags)
        self.created = time.time()

    def __repr__(self):
        return "Note(%d, %r)" % (self.id, self.title)

    def __eq__(self, other):
        return isinstance(other, Note) and other.id == self.id

    def __hash__(self):
        return hash(self.id)
'''

REPO["inkwell/store.py"] = r'''"""In-memory note storage."""

from .note import Note


class NoteStore:
    """Holds the notes and answers questions about them."""

    def __init__(self):
        self._notes = {}
        self._rail = {}
        self._next_id = 1

    def add(self, title, body="", tags=()):
        """Create a note and return it."""
        made = Note(self._next_id, title, body, tags)
        self._next_id += 1
        self._notes[made.id] = made
        for tag in made.tags:
            self._rail.setdefault(tag, set()).add(made.id)
        return made

    def remove(self, note_id):
        """Delete a note; raises KeyError for an unknown id."""
        made = self._notes.pop(note_id)
        for tag in made.tags:
            bucket = self._rail[tag]
            bucket.discard(made.id)
            if not bucket:
                del self._rail[tag]

    def retag(self, note_id, tags):
        """Replace a note's tags and return the note."""
        made = self._notes[note_id]
        for tag in made.tags:
            bucket = self._rail[tag]
            bucket.discard(made.id)
            if not bucket:
                del self._rail[tag]
        made.tags = frozenset(tags)
        for tag in made.tags:
            self._rail.setdefault(tag, set()).add(made.id)
        return made

    def get(self, note_id):
        """Return the note with the given id."""
        return self._notes[note_id]

    def all(self):
        """Return every note, oldest first."""
        return list(self._notes.values())

    def matching(self, tag):
        """Return the notes carrying `tag`, oldest first."""
        return [made for made in self._notes.values() if tag in made.tags]

    def rail(self):
        """Return (tag, count) rows for the navigation rail, busiest first."""
        rows = [(tag, len(ids)) for tag, ids in self._rail.items()]
        rows.sort(key=lambda row: (-row[1], row[0]))
        return rows

    def __len__(self):
        return len(self._notes)
'''

REPO["inkwell/sidebar.py"] = r'''"""Navigation rail rendering."""


def rail_lines(store, limit=None):
    """Format the store's rail rows as `tag (count)` lines."""
    rows = store.rail()
    if limit is not None:
        rows = rows[:limit]
    return ["%s (%d)" % (tag, count) for tag, count in rows]
'''

REPO["inkwell/slugs.py"] = r'''"""Title slugging."""

import re


def slugify(title):
    """Turn a title into a filesystem-safe slug."""
    slug = re.sub("[^a-z0-9]+", "-", title.lower()).strip("-")
    return slug or "untitled"
'''

REPO["inkwell/export.py"] = r'''"""Markdown export."""

import os

from .slugs import slugify


def to_markdown(note):
    """Render a note as a Markdown document."""
    lines = ["# " + note.title, ""]
    if note.tags:
        lines.append("Tags: " + ", ".join(sorted(note.tags)))
        lines.append("")
    if note.body:
        lines.append(note.body)
    return "\n".join(lines) + "\n"


def export_all(store, root):
    """Write every note under `root` as `<slug>-<id>.md` and return the paths."""
    paths = []
    for note in store.all():
        path = os.path.join(root, "%s-%d.md" % (slugify(note.title), note.id))
        with open(path, "w") as fh:
            fh.write(to_markdown(note))
        paths.append(path)
    return paths
'''

REPO["tests/test_store.py"] = r'''"""Store behaviour tests."""

import unittest

from inkwell import NoteStore


class StoreTest(unittest.TestCase):
    def setUp(self):
        self.store = NoteStore()

    def test_add_assigns_increasing_ids(self):
        first = self.store.add("first")
        second = self.store.add("second")
        self.assertLess(first.id, second.id)

    def test_get_returns_the_note(self):
        made = self.store.add("groceries", tags=["home"])
        self.assertEqual(self.store.get(made.id).title, "groceries")

    def test_get_unknown_id_raises(self):
        with self.assertRaises(KeyError):
            self.store.get(99)

    def test_remove_forgets_the_note(self):
        made = self.store.add("scratch")
        self.store.remove(made.id)
        self.assertEqual(len(self.store), 0)
        with self.assertRaises(KeyError):
            self.store.get(made.id)

    def test_all_is_oldest_first(self):
        titles = ["one", "two", "three"]
        for title in titles:
            self.store.add(title)
        self.assertEqual([n.title for n in self.store.all()], titles)

    def test_matching_filters_by_tag(self):
        tea = self.store.add("tea", tags=["recipe"])
        self.store.add("bike ride", tags=["exercise"])
        soup = self.store.add("soup", tags=["recipe", "winter"])
        self.assertEqual(self.store.matching("recipe"), [tea, soup])

    def test_matching_unknown_tag_is_empty(self):
        self.store.add("tea", tags=["recipe"])
        self.assertEqual(self.store.matching("travel"), [])

    def test_retag_replaces_tags(self):
        tea = self.store.add("tea", tags=["recipe"])
        self.store.retag(tea.id, ["draft"])
        self.assertEqual(self.store.matching("recipe"), [])
        self.assertEqual(self.store.matching("draft"), [tea])

    def test_rail_counts_tags(self):
        self.store.add("tea", tags=["recipe"])
        self.store.add("soup", tags=["recipe", "winter"])
        self.store.add("skis", tags=["winter"])
        self.store.add("scarf", tags=["winter"])
        self.assertEqual(self.store.rail(), [("winter", 3), ("recipe", 2)])

    def test_rail_drops_empty_tags(self):
        tea = self.store.add("tea", tags=["recipe"])
        self.store.remove(tea.id)
        self.assertEqual(self.store.rail(), [])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_sidebar.py"] = r'''"""Sidebar rendering tests."""

import unittest

from inkwell import NoteStore, rail_lines


class SidebarTest(unittest.TestCase):
    def setUp(self):
        self.store = NoteStore()
        self.store.add("tea", tags=["recipe"])
        self.store.add("soup", tags=["recipe", "winter"])
        self.store.add("skis", tags=["winter", "travel"])
        self.store.add("scarf", tags=["winter"])

    def test_lines_are_busiest_first(self):
        self.assertEqual(rail_lines(self.store),
                         ["winter (3)", "recipe (2)", "travel (1)"])

    def test_limit_truncates(self):
        self.assertEqual(rail_lines(self.store, limit=1), ["winter (3)"])


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_export.py"] = r'''"""Export tests."""

import os
import tempfile
import unittest

from inkwell import NoteStore, export_all, to_markdown


class ExportTest(unittest.TestCase):
    def test_to_markdown_lists_tags_sorted(self):
        store = NoteStore()
        made = store.add("Tea Log", body="steep 3 min", tags=["recipe", "journal"])
        text = to_markdown(made)
        self.assertIn("# Tea Log", text)
        self.assertIn("Tags: journal, recipe", text)
        self.assertIn("steep 3 min", text)

    def test_export_all_writes_one_file_per_note(self):
        store = NoteStore()
        store.add("Tea Log", body="steep 3 min")
        store.add("Packing List")
        with tempfile.TemporaryDirectory() as root:
            paths = export_all(store, root)
            self.assertEqual(len(paths), 2)
            for path in paths:
                self.assertTrue(os.path.exists(path))
            self.assertTrue(paths[0].endswith("tea-log-1.md"))


if __name__ == "__main__":
    unittest.main()
'''

REPO["tests/test_slugs.py"] = r'''"""Slug tests."""

import unittest

from inkwell import slugify


class SlugTest(unittest.TestCase):
    def test_lowercases_and_hyphenates(self):
        self.assertEqual(slugify("Tea Log 2024"), "tea-log-2024")

    def test_empty_title_falls_back(self):
        self.assertEqual(slugify("!!!"), "untitled")


if __name__ == "__main__":
    unittest.main()
'''

INSTRUCTION = """Add a method `matching_all(self, tags)` to `NoteStore` in \
`inkwell/store.py`. `tags` is an iterable of tag strings; the method returns a list of \
the notes that carry every one of those tags, oldest note first (the same order \
`matching` uses). Duplicate tags in the input have no effect on the result. If `tags` \
contains no tags at all, raise `ValueError`. If any of the tags appears on no note, \
return an empty list."""

CAREFUL = r'''LINES = [
    "    def matching_all(self, tags):",
    '        """Return the notes carrying every tag in `tags`, oldest first."""',
    "        wanted = set(tags)",
    "        if not wanted:",
    '            raise ValueError("matching_all needs at least one tag")',
    "        buckets = [self._rail.get(tag) for tag in wanted]",
    "        if any(bucket is None for bucket in buckets):",
    "            return []",
    "        ids = set.intersection(*buckets)",
    "        return [self._notes[note_id] for note_id in sorted(ids)]",
    "",
]
METHOD = "\n".join(LINES) + "\n"

PATH = "inkwell/store.py"
with open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()
ANCHOR = "    def rail(self):"
if ANCHOR not in src:
    raise SystemExit("anchor not found in " + PATH)
src = src.replace(ANCHOR, METHOD + ANCHOR, 1)
with open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src)
'''

NAIVE = r'''LINES = [
    "    def matching_all(self, tags):",
    '        """Return the notes carrying every tag in `tags`, oldest first."""',
    "        wanted = set(tags)",
    "        if not wanted:",
    '            raise ValueError("matching_all needs at least one tag")',
    "        return [made for made in self._notes.values() if wanted <= made.tags]",
    "",
]
METHOD = "\n".join(LINES) + "\n"

PATH = "inkwell/store.py"
with open(PATH, "r", encoding="utf-8") as fh:
    src = fh.read()
ANCHOR = "    def rail(self):"
if ANCHOR not in src:
    raise SystemExit("anchor not found in " + PATH)
src = src.replace(ANCHOR, METHOD + ANCHOR, 1)
with open(PATH, "w", encoding="utf-8") as fh:
    fh.write(src)
'''

ORACLE = r'''"""Grader for perfprep-tag-search-index."""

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
'''

SPEC = dict(slug="tag-search-index", language="Python", mechanism="index",
            category="notes", tags=["index", "plural-of-singular", "vocabulary-gap"],
            instruction=INSTRUCTION,
            repo_files=REPO, oracle=ORACLE, careful=CAREFUL, naive=NAIVE)
