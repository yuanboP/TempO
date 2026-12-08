## Fault lines for the shift log

Every frame a loom emits carries an optional `fault_label`. When the loom trips
a stop it writes the label of the slot that tripped it into that field; when the
pick ran clean the field is `None`.

The floor supervisor wants the stops for a shift as printable lines. Add a
`fault_lines(frames)` method to `FrameReader` in `loomcraft/reader.py`.

It takes an iterable of `Frame` objects and returns a list of strings, one per
frame that carries a `fault_label`, in the order the frames were given. Frames
with no `fault_label` contribute nothing to the list.

Each line is exactly what `loomcraft.reader.render` produces for the binding the
frame's `fault_label` names, together with that frame. For example, a frame at
pick 12 whose `fault_label` is `"cloth_temp"` renders as:

    pick 12: temp=20.4degC

If a frame's `fault_label` names no slot in the reader's harness, raise
`UnknownSlot` with that label.
