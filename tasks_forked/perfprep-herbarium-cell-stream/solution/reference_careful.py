"""Reference implementation (careful). Run with python3 from the repo root."""

BLOCK = '''

def transcribe_stream(schema, cells):
    """Group a scanner's interleaved ``(sheet_id, caption, text)`` cells.

    Returns ``(sheet_id, record)`` pairs ordered by each sheet's first cell.
    Within a sheet the last cell written to a plain slot wins; repeatable
    slots keep every value in arrival order.
    """
    records = {}
    for sheet_id, caption, raw in cells:
        position = schema.caption_index.get(fold_caption(caption))
        if position is None:
            raise UnknownCaption(caption)
        slot = schema.slots[position]
        record = records.get(sheet_id)
        if record is None:
            record = blank_record(schema)
            records[sheet_id] = record
        value = coerce_cell(slot, raw)
        if slot.repeatable:
            record[slot.key] = tuple(record[slot.key] or ()) + tuple(value or ())
        else:
            record[slot.key] = value
    return list(records.items())
'''

path = "herbarium/transcribe.py"
with open(path) as handle:
    source = handle.read()
with open(path, "w") as handle:
    handle.write(source.rstrip("\n") + "\n" + BLOCK)
print("applied careful ->", path)
