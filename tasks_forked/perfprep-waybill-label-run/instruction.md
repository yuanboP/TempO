Add a slot preview to the preview module.

`waybill.preview` can already read the value bound to a slot, show what one slot of a
template would be filled with, and list a template's unbound slots. Add a function

    preview(template, bindings)

which returns a dict mapping each of the template's slots to the value that would fill
it, in template order.

A slot with no binding is left out of the result. Where two bindings normalise to the
same slot, the first one wins, as everywhere else in the package. A template with no
slots returns an empty dict.

`bindings` is whatever sequence the caller passes.

Keep the existing functions unchanged and the existing test suite passing.
