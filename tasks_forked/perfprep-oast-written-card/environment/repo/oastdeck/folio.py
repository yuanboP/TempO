from oastdeck.errors import UnknownCard


class Folio:
    def __init__(self, entries: dict[str, str] | None = None) -> None:
        self._entries = dict(entries or {})

    def lookup(self, name: str) -> str:
        try:
            return self._entries[name]
        except KeyError as exc:
            raise UnknownCard(name) from exc

    def names(self) -> list[str]:
        return list(self._entries)

    def put(self, name: str, text: str) -> None:
        if not name:
            raise ValueError("card name is empty")
        self._entries[name] = text
