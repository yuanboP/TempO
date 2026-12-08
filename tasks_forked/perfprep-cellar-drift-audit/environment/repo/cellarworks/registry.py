"""Registry -- the cellar office's handle on the vault."""

from .snapshot import CaskSnapshot


class CaskRegistry:
    """Everything the office knows about casks, backed by the shelf ledger."""

    def __init__(self, vault):
        self.vault = vault

    def snapshot(self):
        return CaskSnapshot(self.vault.read_all())

    def dossier(self, code):
        return self.vault.read_all().get(code)

    def codes(self):
        return sorted(self.vault.read_all())

    def held(self, code):
        return code in self.vault.read_all()
