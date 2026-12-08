"""A named collection of protocol sources kept by the lab."""

from __future__ import annotations

from typing import Dict, Iterator, List, Mapping, Optional

from . import compiler


class UnknownProtocol(KeyError):
    """Raised when a protocol name is not in the library."""


class ProtocolLibrary:
    """Holds protocol source text under stable names.

    ``protocol(name)`` hands back the linked protocol for a name; ``source(name)``
    hands back the text it was built from.
    """

    def __init__(self, sources: Optional[Mapping[str, str]] = None) -> None:
        self._sources: Dict[str, str] = dict(sources or {})
        self._linked: Dict[str, compiler.Protocol] = {}

    def add(self, name: str, source: str) -> None:
        self._sources[name] = source
        self._linked.pop(name, None)

    def remove(self, name: str) -> None:
        if name not in self._sources:
            raise UnknownProtocol(name)
        del self._sources[name]
        self._linked.pop(name, None)

    def names(self) -> List[str]:
        return sorted(self._sources)

    def source(self, name: str) -> str:
        try:
            return self._sources[name]
        except KeyError:
            raise UnknownProtocol(name) from None

    def protocol(self, name: str) -> compiler.Protocol:
        linked = self._linked.get(name)
        if linked is None:
            linked = compiler.compile_protocol(self.source(name))
            self._linked[name] = linked
        return linked

    def channels(self, name: str) -> List[str]:
        return list(self.protocol(name).required)

    def __contains__(self, name: object) -> bool:
        return name in self._sources

    def __iter__(self) -> Iterator[str]:
        return iter(self.names())

    def __len__(self) -> int:
        return len(self._sources)
