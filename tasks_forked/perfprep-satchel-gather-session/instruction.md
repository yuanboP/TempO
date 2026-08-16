Add a label sheet to the label module.

`satchel.labels` can already fetch one parcel, format a label from a parcel, print
the label for a single code, and report which codes no depot holds. Add a function

    label_sheet(courier, codes)

which returns one label line per code, in the order the codes were given, formatted
exactly as `label(code, parcel)` formats it.

A code no depot holds gets the line `f"{code} -> not held"` instead, and does not
stop the sheet. The same code may appear more than once and gets a line each time.
An empty code list returns an empty list.

Keep the existing functions unchanged and the existing test suite passing.
