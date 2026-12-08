"""Reading transcribed boxes off a sheet and into a record."""

from .errors import SheetConflict, UnknownCaption
from .schema import fold_caption, resolve_caption
from .values import coerce_cell, is_blank


def blank_record(schema):
    """A record with every slot present and empty."""
    return {slot.key: () if slot.kind == "list" else None for slot in schema.slots}


def transcribe_sheet(schema, entries):
    """Build one record from ``(caption, text)`` pairs read off a single sheet.

    A sheet that writes the same slot twice is a transcription mistake and
    raises :class:`SheetConflict`; repeatable slots accumulate instead.
    """
    index = schema.caption_index
    record = blank_record(schema)
    written = set()
    for caption, raw in entries:
        position = index.get(fold_caption(caption))
        if position is None:
            raise UnknownCaption(caption)
        slot = schema.slots[position]
        value = coerce_cell(slot, raw)
        if slot.key in written:
            if not slot.repeatable:
                raise SheetConflict(slot.key)
            record[slot.key] = record[slot.key] + value
        else:
            record[slot.key] = value
            written.add(slot.key)
    return record


def plan_transcription(schema, captions):
    """Order the slot keys a typist should fill for a stack of like sheets.

    The captions come from the template a batch of sheets was printed with,
    and the plan is what the typist pins above the stack.
    """
    plan = []
    for caption in captions:
        plan.append(schema.slots[resolve_caption(schema.slots, caption)].key)
    for key in schema.required_keys:
        if key not in plan:
            plan.append(key)
    return tuple(plan)


def sheet_completeness(schema, record):
    """Fraction of the schema's required slots this record actually fills."""
    required = schema.required_keys
    if not required:
        return 1.0
    filled = sum(1 for key in required if not is_blank_value(record.get(key)))
    return filled / len(required)


def is_blank_value(value):
    if value is None or value == ():
        return True
    if isinstance(value, str):
        return is_blank(value)
    return False
