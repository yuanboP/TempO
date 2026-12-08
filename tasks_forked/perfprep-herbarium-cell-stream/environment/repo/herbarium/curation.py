"""Later passes over a record: annotations, corrections and audits.

Curators keep writing on sheets long after the first transcription, so a record
is amended many times over its life.
"""

from .errors import UnknownCaption
from .schema import fold_caption, resolve_caption
from .transcribe import blank_record, is_blank_value
from .values import coerce_cell, render_cell


def merge_annotations(schema, record, annotations):
    """Fold a curator's annotation slips into ``record``.

    ``annotations`` maps captions to text. A slip only fills slots the record
    left empty; repeatable slots gain the new values on top of the old.
    """
    index = schema.caption_index
    merged = dict(record)
    for caption, raw in annotations.items():
        position = index.get(fold_caption(caption))
        if position is None:
            raise UnknownCaption(caption)
        slot = schema.slots[position]
        value = coerce_cell(slot, raw)
        if slot.repeatable:
            merged[slot.key] = tuple(merged.get(slot.key) or ()) + tuple(value)
        elif is_blank_value(merged.get(slot.key)):
            merged[slot.key] = value
    return merged


def apply_corrections(schema, record, corrections):
    """Overwrite slots named by ``(caption, text)`` correction pairs."""
    index = schema.caption_index
    corrected = dict(record)
    for caption, raw in corrections:
        position = index.get(fold_caption(caption))
        if position is None:
            raise UnknownCaption(caption)
        slot = schema.slots[position]
        corrected[slot.key] = coerce_cell(slot, raw)
    return corrected


def strike_captions(schema, record, captions):
    """Empty every slot the given captions name."""
    index = schema.caption_index
    struck = dict(record)
    empty = blank_record(schema)
    for caption in captions:
        position = index.get(fold_caption(caption))
        if position is None:
            raise UnknownCaption(caption)
        key = schema.slots[position].key
        struck[key] = empty[key]
    return struck


def missing_required(schema, record):
    """Keys of required slots this record still leaves empty."""
    return tuple(
        key for key in schema.required_keys if is_blank_value(record.get(key))
    )


def adopt_caption(schema, caption, key):
    """Return a schema in which ``caption`` also names the slot keyed ``key``.

    Run by hand when a curator reports an old template wording that nobody
    had recorded against the slot.
    """
    position = resolve_caption(schema.slots, schema.slot(key).caption)
    slots = list(schema.slots)
    slot = slots[position]
    slots[position] = type(slot)(
        key=slot.key,
        caption=slot.caption,
        kind=slot.kind,
        aliases=slot.aliases + (caption,),
        required=slot.required,
        repeatable=slot.repeatable,
    )
    return type(schema)(schema.name, tuple(slots))


def label_lines(schema, record):
    """Render a record as the lines a replacement label would carry."""
    lines = []
    for slot in schema.slots:
        text = render_cell(slot, record.get(slot.key))
        if text:
            lines.append("%s: %s" % (slot.caption, text))
    return tuple(lines)
