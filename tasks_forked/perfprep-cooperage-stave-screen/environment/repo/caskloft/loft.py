from . import form as form_mod


class FormLoft:
    def __init__(self):
        self._forms = {}

    def form_for(self, order):
        key = order.fingerprint()
        held = self._forms.get(key)
        if held is None:
            held = form_mod.raise_form(order)
            self._forms[key] = held
        return held

    def recorded(self, order):
        return order.fingerprint() in self._forms

    def forget(self, order):
        self._forms.pop(order.fingerprint(), None)
