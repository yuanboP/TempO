
import io, os, re, sys

QUERIES = os.path.join("resonance", "queries.py")
INIT = os.path.join("resonance", "__init__.py")


def read(path):
    with io.open(path, encoding="utf-8") as fh:
        return fh.read()


def write(path, text):
    with io.open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def strip_existing(text):
    return re.sub(r"\n\ndef span_any\(.*?(?=\n\ndef |\Z)", "", text, flags=re.S)


def export():
    text = read(INIT)
    if "span_any" in text:
        return
    text = text.replace(
        "from .queries import tagged, count_tagged, earliest_tagged, tagged_at, untagged",
        "from .queries import (\n    tagged,\n    count_tagged,\n    earliest_tagged,\n    tagged_at,\n    untagged,\n    span_any,\n)",
    )
    text = text.replace('    "untagged",\n', '    "untagged",\n    "span_any",\n')
    write(INIT, text)


BODY = '''

def span_any(archive, tags, start, end):
    """Segments carrying any of ``tags`` and live during ``[start, end)``."""
    wanted = frozenset(tags)
    out = [
        segment
        for segment in iter_segments(archive)
        if (segment.tags & wanted)
        and segment.onset < end
        and start < segment.offset
    ]
    out.sort(key=lambda s: (s.onset, s.seg_id))
    return out
'''

text = strip_existing(read(QUERIES))
write(QUERIES, text.rstrip("\n") + "\n" + BODY.lstrip("\n"))
export()
sys.stdout.write("applied naive\n")
