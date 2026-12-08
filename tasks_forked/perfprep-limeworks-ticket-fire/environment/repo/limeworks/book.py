from __future__ import annotations

from limeworks.errors import UnknownBurn


class BurnBook:
    def __init__(self, entries: dict[str, str] | None = None) -> None:
        self._entries: dict[str, str] = dict(entries or {})

    def put(self, name: str, source: str) -> None:
        if not name:
            raise ValueError("burn needs a name")
        self._entries[name] = source

    def drop(self, name: str) -> None:
        self._entries.pop(name, None)

    def source_for(self, name: str) -> str:
        try:
            return self._entries[name]
        except KeyError as exc:
            raise UnknownBurn(name) from exc

    def names(self) -> list[str]:
        return sorted(self._entries)

    def has(self, name: str) -> bool:
        return name in self._entries

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and name in self._entries

    def __len__(self) -> int:
        return len(self._entries)


def house_book() -> BurnBook:
    return BurnBook(
        {
            "chalk-four": (
                "stone: chalk\n"
                "layers: 4\n"
                "eye: 2\n"
                "damper: half\n"
                "poke: 3\n"
                "finish: quick\n"
            ),
            "lime-hydrate": (
                "stone: limestone\n"
                "layers: 3\n"
                "eye: 1\n"
                "damper: open\n"
                "poke: 2\n"
                "finish: hydrate\n"
            ),
            "marble-bank": (
                "stone: marble\n"
                "layers: 5\n"
                "eye: 3\n"
                "damper: shut\n"
                "poke: 4\n"
                "finish: quick\n"
            ),
        }
    )
